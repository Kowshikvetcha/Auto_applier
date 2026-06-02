"""
Files API: auth-gated resume and PDF download.
"""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlmodel.ext.asyncio.session import AsyncSession

from jobagent.auth.deps import CurrentUser
from jobagent.store.db import get_session
from jobagent.store.repo import FileRepo

router = APIRouter(prefix="/files", tags=["files"])


@router.get("/{file_id}")
async def download_file(
    file_id: str,
    current_user: CurrentUser,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> FileResponse:
    """Download a file by ID. Authorization is enforced — users can only access their own files."""
    repo = FileRepo(session)
    record = await repo.get(file_id, current_user.id)

    if not record:
        raise HTTPException(status_code=404, detail="File not found")

    file_path = Path(record.path)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found on disk")

    return FileResponse(
        path=str(file_path),
        filename=record.filename,
        media_type=record.content_type,
    )
