"""
Background analysis task — the "slow path".

Called as a FastAPI BackgroundTask. Queries a strong model (gpt-4o) for
deep resume critique, then writes results back to the database and
updates the session status so the LiveKit agent knows to inject findings.
"""

import json
import logging

from openai import AsyncOpenAI

from app.config import ANALYSIS_MODEL, OPENAI_API_KEY
from app.database import get_db
from app.models import Resume, Session, SessionStatus

logger = logging.getLogger(__name__)

ANALYSIS_SYSTEM_PROMPT = """\
You are a senior career coach and resume expert.
Given the full text of a resume, identify exactly **3 critical flaws** that would
most hurt the candidate's chances. For each flaw provide:
  1. A short title (≤ 8 words).
  2. A one-sentence explanation.
  3. A concrete, actionable fix.

Respond ONLY with valid JSON — an array of 3 objects with keys:
"title", "explanation", "fix".
"""


async def run_resume_analysis(session_id: str) -> None:
    """
    Fetch the raw resume text from the DB, call the analysis model,
    store the results, and flip the session status to READY.
    """
    logger.info("Starting analysis for session %s", session_id)

    try:
        # 1 — Mark session as ANALYZING
        async with get_db() as db:
            session = await db.get(Session, session_id)
            if session is None:
                logger.error("Session %s not found — aborting analysis.", session_id)
                return
            session.status = SessionStatus.ANALYZING

        # 2 — Fetch resume text
        async with get_db() as db:
            resume: Resume | None = await db.get(Resume, session_id)
            # We stored resume with session_id FK; retrieve via relationship
            from sqlalchemy import select
            stmt = select(Resume).where(Resume.session_id == session_id)
            result = await db.execute(stmt)
            resume = result.scalar_one_or_none()

            if resume is None:
                logger.error("Resume for session %s not found.", session_id)
                return
            raw_text = resume.raw_text
            resume_id = resume.id

        # 3 — Call the analysis model
        client = AsyncOpenAI(api_key=OPENAI_API_KEY)
        response = await client.chat.completions.create(
            model=ANALYSIS_MODEL,
            temperature=0.3,
            messages=[
                {"role": "system", "content": ANALYSIS_SYSTEM_PROMPT},
                {"role": "user", "content": raw_text},
            ],
        )
        analysis_text = response.choices[0].message.content.strip()
        
        # Clean markdown code block if present
        if analysis_text.startswith("```json"):
            analysis_text = analysis_text[7:]
        elif analysis_text.startswith("```"):
            analysis_text = analysis_text[3:]
        if analysis_text.endswith("```"):
            analysis_text = analysis_text[:-3]
            
        analysis_text = analysis_text.strip()

        # Validate it's parseable JSON
        json.loads(analysis_text)  # raises on bad JSON

        # 4 — Ingest resume into RAG Vector Store
        from app.rag import ingest_resume
        
        chunks_data = None
        if resume.structured_chunks:
            chunks_data = json.loads(resume.structured_chunks)
            
        ingest_resume(session_id, raw_text, chunks_data)

        # 5 — Persist results & mark session READY
        async with get_db() as db:
            resume = await db.get(Resume, resume_id)
            resume.analysis_result = analysis_text

            session = await db.get(Session, session_id)
            session.status = SessionStatus.READY

        logger.info("Analysis complete for session %s — status → READY", session_id)

    except Exception:
        logger.exception("Analysis failed for session %s", session_id)
        # Mark the session as errored so the voice agent can react gracefully
        try:
            async with get_db() as db:
                session = await db.get(Session, session_id)
                if session:
                    session.status = SessionStatus.ERROR
        except Exception:
            logger.exception("Failed to mark session %s as ERROR", session_id)
