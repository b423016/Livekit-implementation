"""
SQLAlchemy ORM models for the Voice AI Resume Reviewer.

Tables
------
sessions  — tracks each voice-call session and its lifecycle status.
resumes   — stores the raw resume text and the AI-generated analysis.
"""

import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    DateTime,
    Enum,
    ForeignKey,
    String,
    Text,
)
from sqlalchemy.orm import DeclarativeBase, relationship


# ---------------------------------------------------------------------------
# Base
# ---------------------------------------------------------------------------
class Base(DeclarativeBase):
    """Shared declarative base for all models."""
    pass


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------
class SessionStatus(str, enum.Enum):
    """Lifecycle states of a voice session."""
    WAITING = "waiting"          # agent is greeting / buying time
    ANALYZING = "analyzing"      # background analysis in progress
    READY = "ready"              # analysis done, injected into context
    COMPLETED = "completed"      # call ended
    ERROR = "error"


# ---------------------------------------------------------------------------
# Session
# ---------------------------------------------------------------------------
class Session(Base):
    __tablename__ = "sessions"

    id = Column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
        doc="UUID primary key — doubles as the LiveKit room/participant identifier.",
    )
    status = Column(
        Enum(SessionStatus),
        nullable=False,
        default=SessionStatus.WAITING,
    )
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # One session → one resume
    resume = relationship("Resume", back_populates="session", uselist=False)

    def __repr__(self) -> str:
        return f"<Session {self.id} status={self.status.value}>"


# ---------------------------------------------------------------------------
# Resume
# ---------------------------------------------------------------------------
class Resume(Base):
    __tablename__ = "resumes"

    id = Column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    session_id = Column(
        String(36),
        ForeignKey("sessions.id"),
        nullable=False,
        unique=True,
        doc="1-to-1 link back to the parent session.",
    )
    raw_text = Column(
        Text,
        nullable=False,
        doc="Full extracted text from the uploaded resume PDF/file.",
    )
    analysis_result = Column(
        Text,
        nullable=True,
        doc="JSON string containing the 3 critical flaws identified by the analysis model.",
    )
    structured_chunks = Column(
        Text,
        nullable=True,
        doc="JSON string of structurally parsed chunks for RAG.",
    )
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    session = relationship("Session", back_populates="resume")

    def __repr__(self) -> str:
        return f"<Resume {self.id} session={self.session_id}>"
