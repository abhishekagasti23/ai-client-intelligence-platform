"""
JWT token management for the AI Client Intelligence Platform.

Implements IGF §13 security governance:
- HS256 JWT signing with configurable expiry
- Access tokens (short-lived) and refresh tokens (long-lived)
- Token validation raises AuthenticationError on failure
- Never log token values
"""
from __future__ import annotations

import logging
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from jwt.exceptions import DecodeError, ExpiredSignatureError, InvalidTokenError

from shared.exceptions.base import AuthenticationError

logger = logging.getLogger(__name__)

# JWT claim keys
CLAIM_SUB = "sub"          # Subject (user_id)
CLAIM_TYPE = "type"        # Token type: "access" | "refresh"
CLAIM_TENANT = "tenant"    # Tenant ID
CLAIM_ROLES = "roles"      # User roles
CLAIM_JTI = "jti"         # JWT ID (for refresh token rotation)
CLAIM_EXP = "exp"          # Expiry


def create_access_token(
    user_id: str,
    tenant_id: str,
    roles: list[str],
    secret_key: str,
    algorithm: str = "HS256",
    expire_minutes: int = 30,
) -> str:
    """
    Create a short-lived JWT access token.

    Args:
        user_id: UUID string of the authenticated user
        tenant_id: UUID string of the tenant
        roles: List of role names assigned to the user
        secret_key: Secret for signing
        algorithm: JWT algorithm (default: HS256)
        expire_minutes: Token lifetime in minutes (default: 30)

    Returns:
        Signed JWT access token string
    """
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        CLAIM_SUB: user_id,
        CLAIM_TYPE: "access",
        CLAIM_TENANT: tenant_id,
        CLAIM_ROLES: roles,
        CLAIM_JTI: str(uuid.uuid4()),
        "iat": now,
        CLAIM_EXP: now + timedelta(minutes=expire_minutes),
    }
    token = jwt.encode(payload, secret_key, algorithm=algorithm)
    logger.debug("Access token created", user_id=user_id)
    return token


def create_refresh_token(
    user_id: str,
    tenant_id: str,
    secret_key: str,
    algorithm: str = "HS256",
    expire_days: int = 7,
) -> tuple[str, str]:
    """
    Create a long-lived JWT refresh token.

    Returns:
        Tuple of (token_string, jti) — the JTI is stored in DB for rotation.
    """
    now = datetime.now(timezone.utc)
    jti = str(uuid.uuid4())
    payload: dict[str, Any] = {
        CLAIM_SUB: user_id,
        CLAIM_TYPE: "refresh",
        CLAIM_TENANT: tenant_id,
        CLAIM_JTI: jti,
        "iat": now,
        CLAIM_EXP: now + timedelta(days=expire_days),
    }
    token = jwt.encode(payload, secret_key, algorithm=algorithm)
    logger.debug("Refresh token created", user_id=user_id, jti=jti)
    return token, jti


def decode_access_token(
    token: str,
    secret_key: str,
    algorithm: str = "HS256",
) -> dict[str, Any]:
    """
    Decode and validate a JWT access token.

    Args:
        token: JWT string to validate
        secret_key: Secret used to sign the token
        algorithm: JWT algorithm

    Returns:
        Decoded token payload dict

    Raises:
        AuthenticationError: If token is expired, invalid, or wrong type
    """
    try:
        payload = jwt.decode(token, secret_key, algorithms=[algorithm])
    except ExpiredSignatureError:
        raise AuthenticationError(
            message="Token has expired",
            error_code="TOKEN_EXPIRED",
        ) from None
    except (DecodeError, InvalidTokenError) as exc:
        raise AuthenticationError(
            message="Invalid or malformed token",
            error_code="TOKEN_INVALID",
            detail={"reason": str(exc)},
        ) from exc

    if payload.get(CLAIM_TYPE) != "access":
        raise AuthenticationError(
            message="Expected access token",
            error_code="TOKEN_WRONG_TYPE",
        )

    return payload


def decode_refresh_token(
    token: str,
    secret_key: str,
    algorithm: str = "HS256",
) -> dict[str, Any]:
    """
    Decode and validate a JWT refresh token.

    Raises:
        AuthenticationError: If token is expired, invalid, or wrong type
    """
    try:
        payload = jwt.decode(token, secret_key, algorithms=[algorithm])
    except ExpiredSignatureError:
        raise AuthenticationError(
            message="Refresh token has expired — please log in again",
            error_code="REFRESH_TOKEN_EXPIRED",
        ) from None
    except (DecodeError, InvalidTokenError) as exc:
        raise AuthenticationError(
            message="Invalid refresh token",
            error_code="REFRESH_TOKEN_INVALID",
        ) from exc

    if payload.get(CLAIM_TYPE) != "refresh":
        raise AuthenticationError(
            message="Expected refresh token",
            error_code="TOKEN_WRONG_TYPE",
        )

    return payload
