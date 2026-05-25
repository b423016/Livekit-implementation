
import logging
from contextlib import asynccontextmanager

from fastapi import APIRouter, BackgroundTasks, File, HTTPException, UploadFile, status

from app.analysis import run_resume_analysis
from app.database import get_db, init_db
from app.models import Resume, Session, SessionStatus
from app.schemas import ResumeUploadRequest, SessionResponse, SessionStatusResponse
from app.config import LIVEKIT_API_KEY, LIVEKIT_API_SECRET
from livekit import api

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s │ %(name)-20s │ %(levelname)-7s │ %(message)s",
)
logger = logging.getLogger(__name__)

router = APIRouter()


@router.post(
    "/upload-resume",
    response_model=SessionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload resume text and start a coaching session",
)
async def upload_resume(
    body: ResumeUploadRequest,
    background_tasks: BackgroundTasks,
):
    """
    1. Creates a new Session (status = WAITING).
    2. Stores the raw resume text in the Resume table.
    3. Enqueues the background analysis task (the "slow path").
    4. Returns the session_id so the client can join the LiveKit room.
    """
    async with get_db() as db:
        # Create session
        session = Session(status=SessionStatus.WAITING)
        db.add(session)
        await db.flush()  # populate session.id before we reference it

        # Create resume linked to this session
        resume = Resume(
            session_id=session.id,
            raw_text=body.resume_text,
        )
        db.add(resume)

    # Kick off the slow-path analysis in the background
    background_tasks.add_task(run_resume_analysis, session.id)
    logger.info("Session %s created — background analysis enqueued.", session.id)

    # Generate a LiveKit join token for the frontend to connect
    token = api.AccessToken(
        LIVEKIT_API_KEY,
        LIVEKIT_API_SECRET
    ).with_identity(f"user-{session.id}").with_name("Candidate").with_grants(
        api.VideoGrants(room_join=True, room=session.id)
    ).to_jwt()

    # Explicitly dispatch the agent to this room
    from livekit.api import LiveKitAPI, CreateAgentDispatchRequest
    from app.config import LIVEKIT_URL
    
    lkapi = LiveKitAPI(LIVEKIT_URL, LIVEKIT_API_KEY, LIVEKIT_API_SECRET)
    try:
        await lkapi.agent_dispatch.create_dispatch(
            CreateAgentDispatchRequest(
                agent_name="resume-coach",
                room=session.id
            )
        )
    except Exception as e:
        logger.error(f"Failed to dispatch agent: {e}")
    finally:
        await lkapi.aclose()

    return SessionResponse(
        session_id=session.id,
        status=SessionStatus.WAITING,
        message="Session created. Join the LiveKit room to begin your coaching call.",
        livekit_token=token,
    )


@router.post(
    "/upload-resume/file",
    response_model=SessionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a PDF or DOCX resume file",
)
async def upload_resume_file(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
):
    """
    Accepts a .pdf or .docx resume file, extracts the raw text,
    and starts a session identically to the text endpoint.
    """
    filename = file.filename.lower()
    raw_text = ""

    if filename.endswith(".pdf"):
        from app.extraction import extract_pdf_structural
        contents = await file.read()
        raw_text, chunks = extract_pdf_structural(contents)
    elif filename.endswith(".docx"):
        from app.extraction import extract_docx_structural
        contents = await file.read()
        raw_text, chunks = extract_docx_structural(contents)
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only .pdf and .docx files are supported.",
        )

    if len(raw_text.strip()) < 50:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Could not extract enough text from the file. Please check the file content.",
        )

    async with get_db() as db:
        session = Session(status=SessionStatus.WAITING)
        db.add(session)
        await db.flush()

        import json
        resume = Resume(
            session_id=session.id, 
            raw_text=raw_text,
            structured_chunks=json.dumps(chunks) if chunks else None
        )
        db.add(resume)

    background_tasks.add_task(run_resume_analysis, session.id)
    logger.info("File session %s created — background analysis enqueued.", session.id)

    token = api.AccessToken(
        LIVEKIT_API_KEY, LIVEKIT_API_SECRET
    ).with_identity(f"user-{session.id}").with_name("Candidate").with_grants(
        api.VideoGrants(room_join=True, room=session.id)
    ).to_jwt()

    from livekit.api import LiveKitAPI, CreateAgentDispatchRequest
    from app.config import LIVEKIT_URL

    lkapi = LiveKitAPI(LIVEKIT_URL, LIVEKIT_API_KEY, LIVEKIT_API_SECRET)
    try:
        await lkapi.agent_dispatch.create_dispatch(
            CreateAgentDispatchRequest(agent_name="resume-coach", room=session.id)
        )
    except Exception as e:
        logger.error(f"Failed to dispatch agent: {e}")
    finally:
        await lkapi.aclose()

    return SessionResponse(
        session_id=session.id,
        status=SessionStatus.WAITING,
        message="File uploaded. Join the LiveKit room to begin your coaching call.",
        livekit_token=token,
    )


@router.get(
    "/session/{session_id}/status",
    response_model=SessionStatusResponse,
    summary="Check session status and analysis results",
)
async def get_session_status(session_id: str):
    """
    Polls the current status of a session.
    Once status == READY, analysis_result will contain the findings JSON.
    """
    async with get_db() as db:
        session = await db.get(Session, session_id)
        if session is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Session {session_id} not found.",
            )

        # Eagerly load the related resume for the analysis_result
        from sqlalchemy import select
        from app.models import Resume as ResumeModel

        stmt = select(ResumeModel).where(ResumeModel.session_id == session_id)
        result = await db.execute(stmt)
        resume = result.scalar_one_or_none()

    return SessionStatusResponse(
        session_id=session.id,
        status=session.status,
        analysis_result=resume.analysis_result if resume else None,
        created_at=session.created_at,
        updated_at=session.updated_at,
    )


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------
@router.get("/health", include_in_schema=False)
async def health():
    return {"status": "ok"}
