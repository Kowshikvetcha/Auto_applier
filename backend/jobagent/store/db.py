"""Database engine setup and session management."""

from __future__ import annotations

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlmodel import SQLModel
from sqlmodel.ext.asyncio.session import AsyncSession

from jobagent.config import get_settings


def _make_engine():
    settings = get_settings()
    url = settings.database_url
    try:
        is_sqlite = url.startswith("sqlite")
        kwargs: dict = {
            "echo": settings.is_dev,
            "connect_args": {"check_same_thread": False} if is_sqlite else {},
        }
        # PostgreSQL connection pool tuning
        if not is_sqlite:
            kwargs["pool_size"] = 5
            kwargs["max_overflow"] = 10
            kwargs["pool_timeout"] = 30
            kwargs["pool_pre_ping"] = True  # detect stale connections
        return create_async_engine(url, **kwargs)
    except Exception as exc:
        raise RuntimeError(
            f"Failed to create database engine — check DATABASE_URL in .env.\n"
            f"  URL scheme: {url.split(':')[0]!r}\n"
            f"  Error: {exc}"
        ) from exc


engine = _make_engine()

AsyncSessionLocal = sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def create_db_tables() -> None:
    """Create all tables (called on startup)."""
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency for DB session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
