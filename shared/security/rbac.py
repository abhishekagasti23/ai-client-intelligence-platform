"""
RBAC — Role-Based Access Control definitions for the AI Client Intelligence Platform.

Implements IGF §13 security governance.
Roles and permissions are defined here. FastAPI dependencies enforce them.

Stage 1 roles:
- ADMIN: Full access to all platform capabilities
- OPERATOR: Can run discovery jobs, view results, trigger outreach
- VIEWER: Read-only access to all data
- API_CLIENT: Service-to-service API access (future: external clients)

Permissions are granular and mapped to roles.
The `require_permission` decorator is used in API endpoint dependencies.
"""
from __future__ import annotations

from enum import StrEnum
from typing import Callable


class Role(StrEnum):
    """Platform roles."""

    ADMIN = "admin"
    OPERATOR = "operator"
    VIEWER = "viewer"
    API_CLIENT = "api_client"


class Permission(StrEnum):
    """Granular permissions."""

    # Discovery
    DISCOVERY_JOB_CREATE = "discovery:job:create"
    DISCOVERY_JOB_READ = "discovery:job:read"
    DISCOVERY_JOB_CANCEL = "discovery:job:cancel"

    # Businesses
    BUSINESS_READ = "business:read"
    BUSINESS_UPDATE = "business:update"
    BUSINESS_DELETE = "business:delete"

    # Intelligence
    INTELLIGENCE_READ = "intelligence:read"
    INTELLIGENCE_RUN = "intelligence:run"

    # Audits
    AUDIT_CREATE = "audit:create"
    AUDIT_READ = "audit:read"

    # Scoring
    SCORING_READ = "scoring:read"
    SCORING_RUN = "scoring:run"

    # Outreach
    OUTREACH_CREATE = "outreach:create"
    OUTREACH_READ = "outreach:read"
    OUTREACH_CANCEL = "outreach:cancel"
    OPT_OUT_MANAGE = "outreach:opt_out:manage"

    # CRM
    CRM_READ = "crm:read"
    CRM_UPDATE = "crm:update"
    CRM_CREATE = "crm:create"

    # Admin
    USER_MANAGE = "user:manage"
    TENANT_MANAGE = "tenant:manage"
    SYSTEM_CONFIG = "system:config"


# Role → Permission mapping
ROLE_PERMISSIONS: dict[Role, frozenset[Permission]] = {
    Role.ADMIN: frozenset(Permission),  # All permissions

    Role.OPERATOR: frozenset([
        Permission.DISCOVERY_JOB_CREATE,
        Permission.DISCOVERY_JOB_READ,
        Permission.DISCOVERY_JOB_CANCEL,
        Permission.BUSINESS_READ,
        Permission.BUSINESS_UPDATE,
        Permission.INTELLIGENCE_READ,
        Permission.INTELLIGENCE_RUN,
        Permission.AUDIT_CREATE,
        Permission.AUDIT_READ,
        Permission.SCORING_READ,
        Permission.SCORING_RUN,
        Permission.OUTREACH_CREATE,
        Permission.OUTREACH_READ,
        Permission.OUTREACH_CANCEL,
        Permission.OPT_OUT_MANAGE,
        Permission.CRM_READ,
        Permission.CRM_UPDATE,
        Permission.CRM_CREATE,
    ]),

    Role.VIEWER: frozenset([
        Permission.DISCOVERY_JOB_READ,
        Permission.BUSINESS_READ,
        Permission.INTELLIGENCE_READ,
        Permission.AUDIT_READ,
        Permission.SCORING_READ,
        Permission.OUTREACH_READ,
        Permission.CRM_READ,
    ]),

    Role.API_CLIENT: frozenset([
        Permission.DISCOVERY_JOB_READ,
        Permission.BUSINESS_READ,
        Permission.AUDIT_READ,
        Permission.SCORING_READ,
    ]),
}


def get_permissions_for_roles(roles: list[str]) -> frozenset[Permission]:
    """
    Return the union of permissions for a list of role names.

    Args:
        roles: List of role name strings (from JWT claims)

    Returns:
        Frozenset of permissions granted to any of the given roles
    """
    permissions: set[Permission] = set()
    for role_str in roles:
        try:
            role = Role(role_str)
            permissions.update(ROLE_PERMISSIONS.get(role, frozenset()))
        except ValueError:
            pass  # Unknown role — no permissions granted
    return frozenset(permissions)


def has_permission(roles: list[str], permission: Permission) -> bool:
    """
    Check if a user with the given roles has a specific permission.

    Args:
        roles: List of role name strings
        permission: The permission to check

    Returns:
        True if any role grants the permission
    """
    return permission in get_permissions_for_roles(roles)
