"""
FastAPI dependency injection for the AI Client Intelligence Platform.

Provides reusable dependencies for:
- Database session (get_db)
- Current authenticated user (get_current_user)
- AI provider (get_ai_provider)
- Event dispatcher (get_event_dispatcher)
- Permission enforcement (require_permission)
- Feature flag enforcement (require_feature)

Usage in endpoints:
    @router.get("/businesses")
    async def list_businesses(
        db: AsyncSession = Depends(get_db),
        user: AuthenticatedUser = Depends(get_current_user),
        _: None = Depends(require_permission(Permission.BUSINESS_READ)),
    ):
        ...
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass

import structlog
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from shared.exceptions.base import (
    AuthenticationError,
    AuthorizationError,
    FeatureDisabledError,
)
from shared.security.jwt import decode_access_token
from shared.security.rbac import Permission, has_permission

logger = structlog.get_logger(__name__)

# HTTP Bearer token extractor
_bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class AuthenticatedUser:
    """Decoded JWT payload — the authenticated user context."""

    user_id: uuid.UUID
    tenant_id: uuid.UUID
    roles: list[str]
    email: str = ""

    def has_permission(self, permission: Permission) -> bool:
        """Check if this user has the specified permission."""
        return has_permission(self.roles, permission)


async def get_db(request: Request) -> AsyncSession:  # type: ignore[return]
    """
    FastAPI dependency that yields an async database session.

    The session is committed on success and rolled back on exception.
    Always closed at the end of the request.
    """
    session_factory = request.app.state.session_factory
    async with session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> AuthenticatedUser:
    """
    FastAPI dependency that validates the JWT and returns the authenticated user.

    Raises:
        AuthenticationError: If no token is provided or the token is invalid
    """
    if credentials is None:
        raise AuthenticationError(
            message="Authentication required — provide a Bearer token",
            error_code="MISSING_TOKEN",
        )

    settings = request.app.state.settings
    payload = decode_access_token(
        token=credentials.credentials,
        secret_key=settings.secret_key,
        algorithm=settings.jwt_algorithm,
    )

    try:
        user_id = uuid.UUID(payload["sub"])
        tenant_id = uuid.UUID(payload["tenant"])
        roles: list[str] = payload.get("roles", [])
    except (KeyError, ValueError) as exc:
        raise AuthenticationError(
            message="Token payload is malformed",
            error_code="TOKEN_MALFORMED",
        ) from exc

    return AuthenticatedUser(
        user_id=user_id,
        tenant_id=tenant_id,
        roles=roles,
    )


async def get_optional_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> AuthenticatedUser | None:
    """
    Like get_current_user but returns None instead of raising if no token provided.
    Useful for endpoints that work differently for authenticated vs anonymous users.
    """
    if credentials is None:
        return None
    try:
        return await get_current_user(request, credentials)
    except AuthenticationError:
        return None


def require_permission(permission: Permission):
    """
    FastAPI dependency factory that enforces a specific permission.

    Usage:
        @router.post("/jobs")
        async def create_job(
            _perm: None = Depends(require_permission(Permission.DISCOVERY_JOB_CREATE)),
            user: AuthenticatedUser = Depends(get_current_user),
        ):
    """
    async def _check_permission(
        user: AuthenticatedUser = Depends(get_current_user),
    ) -> None:
        if not user.has_permission(permission):
            raise AuthorizationError(
                message=f"Permission denied: {permission.value} is required",
                error_code="PERMISSION_DENIED",
                detail={"required_permission": permission.value, "user_roles": user.roles},
            )

    return _check_permission


def require_feature(feature_flag_name: str):
    """
    FastAPI dependency factory that enforces a feature flag.

    Raises FeatureDisabledError if the feature is disabled in settings.

    Usage:
        @router.post("/outreach/sequences")
        async def create_sequence(
            _feat: None = Depends(require_feature("feature_outreach_enabled")),
        ):
    """
    async def _check_feature(request: Request) -> None:
        settings = request.app.state.settings
        is_enabled = getattr(settings, feature_flag_name, False)
        if not is_enabled:
            raise FeatureDisabledError(feature_name=feature_flag_name)

    return _check_feature


async def get_ai_provider(request: Request):
    """FastAPI dependency that returns the configured AI provider."""
    return request.app.state.ai_provider


async def get_event_dispatcher(request: Request):
    """FastAPI dependency that returns the event dispatcher."""
    return request.app.state.event_dispatcher
