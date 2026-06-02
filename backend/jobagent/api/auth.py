"""
Auth routes: signup (invite-based), login, logout, password reset.
"""

from __future__ import annotations

from typing import Annotated, Optional

import structlog
from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, EmailStr
from sqlmodel.ext.asyncio.session import AsyncSession

from jobagent.auth.deps import CurrentUser
from jobagent.auth.password import hash_password, verify_password
from jobagent.auth.session import (
    SESSION_COOKIE,
    create_reset_token,
    create_session_token,
    decode_reset_token,
)
from jobagent.config import get_settings
from jobagent.models import User, UserSettings
from jobagent.store.db import get_session
from jobagent.store.repo import UserRepo, SettingsRepo

log = structlog.get_logger()
router = APIRouter(prefix="/auth", tags=["auth"])


# ─── Schemas ──────────────────────────────────────────────────────────────────

class SignupRequest(BaseModel):
    email: EmailStr
    password: str
    invite_code: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class ResetRequestBody(BaseModel):
    email: EmailStr


class ResetConfirmBody(BaseModel):
    token: str
    new_password: str


class UserResponse(BaseModel):
    id: str
    email: str
    role: str
    onboarding_complete: bool


# ─── Routes ───────────────────────────────────────────────────────────────────

@router.post("/signup", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def signup(
    body: SignupRequest,
    response: Response,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> UserResponse:
    settings = get_settings()

    if settings.invite_signups_only:
        if body.invite_code not in settings.invite_code_list:
            raise HTTPException(status_code=403, detail="Invalid invite code")

    repo = UserRepo(session)
    if await repo.get_by_email(body.email):
        raise HTTPException(status_code=409, detail="Email already registered")

    if len(body.password) < 8:
        raise HTTPException(status_code=422, detail="Password must be at least 8 characters")

    user = User(
        email=body.email,
        password_hash=hash_password(body.password),
    )
    user = await repo.create(user)

    # Create default settings
    settings_repo = SettingsRepo(session)
    await settings_repo.get_or_create(user.id)

    # Set session cookie
    token = create_session_token(user.id)
    response.set_cookie(
        SESSION_COOKIE,
        token,
        httponly=True,
        samesite="lax",
        max_age=settings.session_max_age,
        secure=not settings.is_dev,
    )

    log.info("user.signup", user_id=user.id, email=user.email)
    return UserResponse(
        id=user.id,
        email=user.email,
        role=user.role,
        onboarding_complete=user.onboarding_complete,
    )


@router.post("/login", response_model=UserResponse)
async def login(
    body: LoginRequest,
    response: Response,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> UserResponse:
    repo = UserRepo(session)
    user = await repo.get_by_email(body.email)
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account disabled")

    cfg = get_settings()
    token = create_session_token(user.id)
    response.set_cookie(
        SESSION_COOKIE,
        token,
        httponly=True,
        samesite="lax",
        max_age=cfg.session_max_age,
        secure=not cfg.is_dev,
    )

    log.info("user.login", user_id=user.id)
    return UserResponse(
        id=user.id,
        email=user.email,
        role=user.role,
        onboarding_complete=user.onboarding_complete,
    )


@router.post("/logout")
async def logout(response: Response) -> dict:
    response.delete_cookie(SESSION_COOKIE)
    return {"ok": True}


@router.get("/me", response_model=UserResponse)
async def me(current_user: CurrentUser) -> UserResponse:
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        role=current_user.role,
        onboarding_complete=current_user.onboarding_complete,
    )


@router.post("/reset/request")
async def request_reset(
    body: ResetRequestBody,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict:
    """Request a password reset. Always returns 200 (no email enumeration)."""
    repo = UserRepo(session)
    user = await repo.get_by_email(body.email)
    if user:
        token = create_reset_token(body.email)
        # In production, send via email. For now log it.
        log.info("password.reset_requested", email=body.email, token=token[:8] + "...")
        # TODO: send email
    return {"ok": True, "message": "If that email is registered, a reset link has been sent."}


@router.post("/reset/confirm")
async def confirm_reset(
    body: ResetConfirmBody,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> dict:
    email = decode_reset_token(body.token)
    if not email:
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")

    if len(body.new_password) < 8:
        raise HTTPException(status_code=422, detail="Password must be at least 8 characters")

    repo = UserRepo(session)
    user = await repo.get_by_email(email)
    if not user:
        raise HTTPException(status_code=400, detail="User not found")

    user.password_hash = hash_password(body.new_password)
    await repo.update(user)
    log.info("password.reset_complete", user_id=user.id)
    return {"ok": True}
