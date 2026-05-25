"""
Pydantic schemas for request / response validation.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.models import SessionStatus


# ---------------------------------------------------------------------------
# Requests
# ---------------------------------------------------------------------------
class ResumeUploadRequest(BaseModel):
    """Body for POST /upload-resume when sending raw text directly."""
    resume_text: str = Field(
        ...,
        min_length=50,
        description="Raw text content of the resume (min 50 chars).",
    )


# ---------------------------------------------------------------------------
# Responses
# ---------------------------------------------------------------------------
class SessionResponse(BaseModel):
    """Returned after a successful upload — gives the client the session ID
    it needs to join the LiveKit room."""
    session_id: str
    status: SessionStatus
    message: str
    livekit_token: str



class SessionStatusResponse(BaseModel):
    """Returned by GET /session/{id}/status."""
    session_id: str
    status: SessionStatus
    analysis_result: Optional[str] = None
    created_at: datetime
    updated_at: datetime
