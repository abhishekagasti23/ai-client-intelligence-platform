"""
Password hashing for the AI Client Intelligence Platform.

Uses bcrypt directly (passlib removed due to Python 3.12 deprecation of crypt module).
Never store plain-text passwords. Never log passwords at any level.
"""
from __future__ import annotations

import logging

import bcrypt

logger = logging.getLogger(__name__)

_BCRYPT_ROUNDS = 12


def hash_password(plain_password: str) -> str:
    """Hash a plain-text password using bcrypt."""
    salt = bcrypt.gensalt(rounds=_BCRYPT_ROUNDS)
    hashed = bcrypt.hashpw(plain_password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain-text password against a stored bcrypt hash."""
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            hashed_password.encode("utf-8"),
        )
    except Exception:
        logger.warning("Password verification encountered malformed hash")
        return False


def needs_rehash(hashed_password: str) -> bool:
    """
    Check if a stored hash needs to be rehashed.
    bcrypt does not support automatic rehash detection without passlib.
    Returns False by default; implement version-based detection if needed.
    """
    try:
        rounds = int(hashed_password.split("$")[2])
        return rounds < _BCRYPT_ROUNDS
    except (IndexError, ValueError):
        return True
