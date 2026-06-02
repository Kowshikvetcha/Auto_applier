"""
Password hashing using Argon2.
"""

from __future__ import annotations

import structlog
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

log = structlog.get_logger()
_ph = PasswordHasher()


def hash_password(plain: str) -> str:
    return _ph.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return _ph.verify(hashed, plain)
    except VerifyMismatchError:
        # Normal wrong-password path — not an error
        return False
    except (InvalidHashError, VerificationError) as exc:
        # Corrupted or unsupported hash format in the database
        log.error("password.verify_error", error=str(exc))
        return False


def needs_rehash(hashed: str) -> bool:
    return _ph.check_needs_rehash(hashed)
