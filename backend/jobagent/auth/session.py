"""
Session management using signed cookies (httpOnly, SameSite=Lax).
"""

from __future__ import annotations

from typing import Optional

from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from fastapi import Cookie, HTTPException, status

from jobagent.config import get_settings

SESSION_COOKIE = "session"


def _get_serializer() -> URLSafeTimedSerializer:
    settings = get_settings()
    return URLSafeTimedSerializer(settings.session_secret, salt="session")


def create_session_token(user_id: str) -> str:
    """Create a signed session token."""
    s = _get_serializer()
    return s.dumps({"user_id": user_id})


def decode_session_token(token: str) -> Optional[str]:
    """Decode a session token and return user_id, or None if invalid."""
    settings = get_settings()
    s = _get_serializer()
    try:
        data = s.loads(token, max_age=settings.session_max_age)
        return data.get("user_id")
    except (BadSignature, SignatureExpired):
        return None


def create_reset_token(email: str) -> str:
    """Create a short-lived password reset token."""
    s = URLSafeTimedSerializer(get_settings().session_secret, salt="reset")
    return s.dumps({"email": email})


def decode_reset_token(token: str) -> Optional[str]:
    """Decode a reset token and return email, or None if invalid (15 min max)."""
    s = URLSafeTimedSerializer(get_settings().session_secret, salt="reset")
    try:
        data = s.loads(token, max_age=900)  # 15 minutes
        return data.get("email")
    except (BadSignature, SignatureExpired):
        return None
