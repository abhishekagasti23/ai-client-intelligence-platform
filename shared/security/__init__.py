"""Security package — JWT, passwords, RBAC, middleware."""
from shared.security.jwt import (
    create_access_token,
    create_refresh_token,
    decode_access_token,
    decode_refresh_token,
)
from shared.security.passwords import hash_password, verify_password, needs_rehash
from shared.security.rbac import Role, Permission, has_permission, get_permissions_for_roles
from shared.security.middleware import SecurityHeadersMiddleware

__all__ = [
    "create_access_token",
    "create_refresh_token",
    "decode_access_token",
    "decode_refresh_token",
    "hash_password",
    "verify_password",
    "needs_rehash",
    "Role",
    "Permission",
    "has_permission",
    "get_permissions_for_roles",
    "SecurityHeadersMiddleware",
]
