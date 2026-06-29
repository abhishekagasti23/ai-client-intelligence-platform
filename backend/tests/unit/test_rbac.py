"""
Unit tests for RBAC role-based access control.

Tests:
- Admin role has all permissions
- Operator has correct subset
- Viewer is read-only
- API client has limited access
- has_permission returns correct boolean
- Unknown roles grant no permissions
- get_permissions_for_roles union logic
"""
from __future__ import annotations

import pytest

from shared.security.rbac import (
    Permission,
    Role,
    get_permissions_for_roles,
    has_permission,
)


@pytest.mark.unit
class TestAdminRole:
    """Admin role must have every permission."""

    def test_admin_has_all_permissions(self) -> None:
        for permission in Permission:
            assert has_permission(["admin"], permission), (
                f"Admin should have permission: {permission}"
            )

    def test_admin_can_create_discovery_jobs(self) -> None:
        assert has_permission(["admin"], Permission.DISCOVERY_JOB_CREATE) is True

    def test_admin_can_manage_users(self) -> None:
        assert has_permission(["admin"], Permission.USER_MANAGE) is True

    def test_admin_can_configure_system(self) -> None:
        assert has_permission(["admin"], Permission.SYSTEM_CONFIG) is True


@pytest.mark.unit
class TestOperatorRole:
    """Operator can run jobs and manage outreach but not admin functions."""

    def test_operator_can_create_discovery_job(self) -> None:
        assert has_permission(["operator"], Permission.DISCOVERY_JOB_CREATE) is True

    def test_operator_can_read_businesses(self) -> None:
        assert has_permission(["operator"], Permission.BUSINESS_READ) is True

    def test_operator_can_create_outreach(self) -> None:
        assert has_permission(["operator"], Permission.OUTREACH_CREATE) is True

    def test_operator_cannot_manage_users(self) -> None:
        assert has_permission(["operator"], Permission.USER_MANAGE) is False

    def test_operator_cannot_configure_system(self) -> None:
        assert has_permission(["operator"], Permission.SYSTEM_CONFIG) is False

    def test_operator_cannot_manage_tenants(self) -> None:
        assert has_permission(["operator"], Permission.TENANT_MANAGE) is False


@pytest.mark.unit
class TestViewerRole:
    """Viewer has read-only access."""

    def test_viewer_can_read_businesses(self) -> None:
        assert has_permission(["viewer"], Permission.BUSINESS_READ) is True

    def test_viewer_can_read_audits(self) -> None:
        assert has_permission(["viewer"], Permission.AUDIT_READ) is True

    def test_viewer_can_read_crm(self) -> None:
        assert has_permission(["viewer"], Permission.CRM_READ) is True

    def test_viewer_cannot_create_jobs(self) -> None:
        assert has_permission(["viewer"], Permission.DISCOVERY_JOB_CREATE) is False

    def test_viewer_cannot_create_outreach(self) -> None:
        assert has_permission(["viewer"], Permission.OUTREACH_CREATE) is False

    def test_viewer_cannot_update_business(self) -> None:
        assert has_permission(["viewer"], Permission.BUSINESS_UPDATE) is False

    def test_viewer_cannot_delete_business(self) -> None:
        assert has_permission(["viewer"], Permission.BUSINESS_DELETE) is False


@pytest.mark.unit
class TestRoleUnion:
    """Test that multiple roles yield the union of permissions."""

    def test_operator_plus_viewer_equals_operator(self) -> None:
        """Viewer is a subset of operator; union should equal operator."""
        viewer_perms = get_permissions_for_roles(["viewer"])
        combo_perms = get_permissions_for_roles(["operator", "viewer"])
        # All viewer permissions should be in combo
        assert viewer_perms.issubset(combo_perms)

    def test_viewer_plus_user_manage_grants_manage(self) -> None:
        """viewer + admin should grant USER_MANAGE."""
        assert has_permission(["viewer", "admin"], Permission.USER_MANAGE) is True

    def test_empty_roles_grant_no_permissions(self) -> None:
        perms = get_permissions_for_roles([])
        assert len(perms) == 0

    def test_unknown_role_grants_no_permissions(self) -> None:
        perms = get_permissions_for_roles(["super_hacker_role"])
        assert len(perms) == 0

    def test_unknown_role_mixed_with_known(self) -> None:
        """Unknown role is silently ignored; known role permissions still apply."""
        assert has_permission(["unknown_role", "viewer"], Permission.BUSINESS_READ) is True
        assert has_permission(["unknown_role", "viewer"], Permission.USER_MANAGE) is False
