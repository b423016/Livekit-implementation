"""
LaTeX Writer Agent — joins the same LiveKit room as the Voice Coach and streams
LaTeX resume code token-by-token via the "latex" data channel.

Triggered by the Voice Coach's `request_latex_rewrite` tool (which dispatches this agent).
Shares memory with the Voice Coach via:
  - SQLite: session status + analysis_result
  - ChromaDB: resume chunks (same collection, same session_id)
"""

import asyncio
import json
import logging
import os
from dotenv import load_dotenv

from livekit import rtc
from livekit.agents import AgentServer, JobContext, AutoSubscribe
from openai import AsyncOpenAI

from sqlalchemy import select
from app.database import get_db
from app.models import Session as DBSession, SessionStatus, Resume as DBResume
from app.rag import search_resume

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("latex-agent")

# Run on a different port than the voice-coach agent to avoid port collisions
server = AgentServer(port=8082)

LATEX_SYSTEM_PROMPT = """You are a professional LaTeX resume typesetter. 
Your job is to take a resume (provided in plain text) along with any critique,
and produce a clean, well-formatted LaTeX document.

Rules:
- Use the `\\documentclass[11pt,a4paper]{{article}}` class.
- Use standard packages: geometry, fontenc, inputenc, hyperref, enumitem, titlesec.
- Structure sections: Summary/Objective, Experience, Education, Skills, Projects (if present).
- Use \\section{{}} for headers, \\textbf{{}} for company names, itemize for bullet points.
- Do NOT use any external templates or packages not listed above.
- Output ONLY the raw LaTeX source. No explanations, no markdown fences."""


async def _fetch_session_data(session_id: str) -> tuple[str, str]:
    """
    Returns (raw_resume_text, analysis_json_str) from the database.
    Blocks until the session is READY (up to 60s).
    """
    for _ in range(30):
        async with get_db() as db:
            session = await db.get(DBSession, session_id)
            if session and session.status == SessionStatus.READY:
                stmt = select(DBResume).where(DBResume.session_id == session_id)
                result = await db.execute(stmt)
                resume = result.scalar_one_or_none()
                if resume:
                    return resume.raw_text or "", resume.analysis_result or ""
        await asyncio.sleep(2)
    return "", ""


async def _publish(room: rtc.Room, payload: dict):
    """Helper to publish a JSON data packet on the 'latex' topic."""
    data = json.dumps(payload).encode("utf-8")
    await room.local_participant.publish_data(data, topic="latex")


@server.rtc_session(agent_name="latex-writer")
async def entrypoint(ctx: JobContext):
    logger.info(f"LaTeX agent connecting to room: {ctx.room.name}")
    await ctx.connect(auto_subscribe=AutoSubscribe.SUBSCRIBE_NONE)

    room = ctx.room
    session_id = room.name

    # Signal: agent is starting
    await _publish(room, {"type": "latex_start"})

    # 1. Fetch shared session data (wait for analysis to be ready)
    raw_text, analysis = await _fetch_session_data(session_id)

    if not raw_text:
        await _publish(room, {"type": "latex_error", "message": "No resume data found."})
        return

    # 2. Also grab the most relevant RAG chunks to enrich the context
    rag_context = await asyncio.to_thread(
        search_resume, session_id, "full resume experience education skills", n_results=5
    )

    user_prompt = f"""Here is the resume text:
<resume>
{raw_text}
</resume>

Critique findings (JSON):
<critique>
{analysis}
</critique>

Additional structured context from the resume:
<context>
{rag_context}
</context>

Please produce the complete LaTeX source for this resume."""

    # 3. Stream OpenAI response token by token → publish via data channel
    client = AsyncOpenAI()
    full_latex = ""

    try:
        stream = await client.chat.completions.create(
            model=os.getenv("VOICE_MODEL", "gpt-4o-mini"),
            messages=[
                {"role": "system", "content": LATEX_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            stream=True,
            temperature=0.3,
        )

        async for chunk in stream:
            token = chunk.choices[0].delta.content
            if token:
                full_latex += token
                await _publish(room, {"type": "latex_chunk", "text": token})
                # Small delay so the frontend can render smoothly
                await asyncio.sleep(0.005)

    except Exception as e:
        logger.exception("LaTeX generation failed")
        await _publish(room, {"type": "latex_error", "message": str(e)})
        return

    # 4. Signal done
    await _publish(room, {"type": "latex_done"})
    logger.info(f"LaTeX agent finished for session {session_id} ({len(full_latex)} chars)")


if __name__ == "__main__":
    from livekit.agents import cli
    cli.run_app(server)
