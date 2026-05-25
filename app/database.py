"""
Async SQLAlchemy engine & session factory for SQLite.

Usage in FastAPI endpoints:
    async with get_db() as session:
        ...
"""

from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from app.config import DATABASE_URL

# ---------------------------------------------------------------------------
# Engine  (aiosqlite driver for fully-async SQLite access)
# ---------------------------------------------------------------------------
engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    # SQLite doesn't benefit from a large pool; keep it simple.
    connect_args={"check_same_thread": False},
)

# ---------------------------------------------------------------------------
# Session factory
# ---------------------------------------------------------------------------
async_session_factory = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


@asynccontextmanager
async def get_db():
    """Yield an async session and guarantee cleanup."""
    session = async_session_factory()
    try:
        yield session
        await session.commit()
    except Exception:
        await session.rollback()
        raise
    finally:
        await session.close()


async def init_db():
    """Create all tables defined by the ORM metadata (idempotent)."""
    from app.models import Base  # noqa: local import to avoid circular deps

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
