"""Initial schema — users, tenants, roles, permissions, refresh_tokens

Revision ID: 0001
Revises:
Create Date: 2025-01-01 00:00:00.000000

This is the foundation migration. All subsequent migrations depend on this.
Creates:
  - tenants: Multi-tenancy support (Phase 2; default tenant seeded for Stage 1)
  - users: Platform user accounts with bcrypt-hashed passwords
  - roles: RBAC role definitions
  - permissions: Granular permission definitions
  - user_roles: Many-to-many: users ↔ roles
  - role_permissions: Many-to-many: roles ↔ permissions
  - refresh_tokens: JWT refresh token storage for rotation
"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB, UUID

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Default tenant UUID — all Stage 1 data belongs to this tenant
DEFAULT_TENANT_ID = "00000000-0000-0000-0000-000000000001"


def upgrade() -> None:
    # ── Create platform schema ─────────────────────────────────────────────────
    op.execute("CREATE SCHEMA IF NOT EXISTS platform")

    # ── tenants ───────────────────────────────────────────────────────────────
    op.create_table(
        "tenants",
        sa.Column(
            "id",
            UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("slug", sa.String(100), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column(
            "settings",
            JSONB(),
            nullable=False,
            server_default="{}",
            comment="Tenant-specific configuration (JSON)",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.UniqueConstraint("slug", name="uq_tenants_slug"),
        schema="platform",
        comment="Tenants — multi-tenancy support (Phase 2; default tenant for Stage 1)",
    )

    # ── users ──────────────────────────────────────────────────────────────────
    op.create_table(
        "users",
        sa.Column(
            "id",
            UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "tenant_id",
            UUID(as_uuid=True),
            sa.ForeignKey("platform.tenants.id", ondelete="CASCADE"),
            nullable=False,
            server_default=sa.text(f"'{DEFAULT_TENANT_ID}'::uuid"),
        ),
        sa.Column("email", sa.String(320), nullable=False),
        sa.Column("email_verified", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("hashed_password", sa.String(128), nullable=False),
        sa.Column("full_name", sa.String(200), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("is_superuser", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column(
            "last_login_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        # Email must be unique per tenant
        sa.UniqueConstraint("tenant_id", "email", name="uq_users_tenant_email"),
        schema="platform",
        comment="Platform user accounts",
    )
    op.create_index(
        "ix_users_email",
        "users",
        ["email"],
        schema="platform",
    )
    op.create_index(
        "ix_users_tenant_id",
        "users",
        ["tenant_id"],
        schema="platform",
    )

    # ── roles ──────────────────────────────────────────────────────────────────
    op.create_table(
        "roles",
        sa.Column(
            "id",
            UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("name", sa.String(50), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.UniqueConstraint("name", name="uq_roles_name"),
        schema="platform",
        comment="RBAC role definitions",
    )

    # ── permissions ────────────────────────────────────────────────────────────
    op.create_table(
        "permissions",
        sa.Column(
            "id",
            UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.UniqueConstraint("name", name="uq_permissions_name"),
        schema="platform",
        comment="Granular permission definitions",
    )

    # ── user_roles (many-to-many) ──────────────────────────────────────────────
    op.create_table(
        "user_roles",
        sa.Column(
            "user_id",
            UUID(as_uuid=True),
            sa.ForeignKey("platform.users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "role_id",
            UUID(as_uuid=True),
            sa.ForeignKey("platform.roles.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "granted_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.PrimaryKeyConstraint("user_id", "role_id", name="pk_user_roles"),
        schema="platform",
    )

    # ── role_permissions (many-to-many) ───────────────────────────────────────
    op.create_table(
        "role_permissions",
        sa.Column(
            "role_id",
            UUID(as_uuid=True),
            sa.ForeignKey("platform.roles.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "permission_id",
            UUID(as_uuid=True),
            sa.ForeignKey("platform.permissions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("role_id", "permission_id", name="pk_role_permissions"),
        schema="platform",
    )

    # ── refresh_tokens ─────────────────────────────────────────────────────────
    op.create_table(
        "refresh_tokens",
        sa.Column(
            "id",
            UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "user_id",
            UUID(as_uuid=True),
            sa.ForeignKey("platform.users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "jti",
            sa.String(36),
            nullable=False,
            comment="JWT ID — must be unique; checked on refresh to prevent replay attacks",
        ),
        sa.Column(
            "expires_at",
            sa.DateTime(timezone=True),
            nullable=False,
        ),
        sa.Column("is_revoked", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.UniqueConstraint("jti", name="uq_refresh_tokens_jti"),
        schema="platform",
        comment="JWT refresh token storage for rotation and revocation",
    )
    op.create_index(
        "ix_refresh_tokens_user_id",
        "refresh_tokens",
        ["user_id"],
        schema="platform",
    )
    op.create_index(
        "ix_refresh_tokens_expires_at",
        "refresh_tokens",
        ["expires_at"],
        schema="platform",
        comment="For efficient cleanup of expired tokens",
    )

    # ── Seed default tenant ────────────────────────────────────────────────────
    op.execute(f"""
        INSERT INTO platform.tenants (id, name, slug, is_active)
        VALUES (
            '{DEFAULT_TENANT_ID}'::uuid,
            'default',
            'default',
            true
        )
        ON CONFLICT DO NOTHING;
    """)

    # ── Seed default roles ─────────────────────────────────────────────────────
    op.execute("""
        INSERT INTO platform.roles (name, description) VALUES
            ('admin', 'Full platform access — all operations permitted'),
            ('operator', 'Run jobs, view results, manage outreach'),
            ('viewer', 'Read-only access to all platform data'),
            ('api_client', 'Service-to-service API access')
        ON CONFLICT (name) DO NOTHING;
    """)


def downgrade() -> None:
    op.drop_table("refresh_tokens", schema="platform")
    op.drop_table("role_permissions", schema="platform")
    op.drop_table("user_roles", schema="platform")
    op.drop_table("permissions", schema="platform")
    op.drop_table("roles", schema="platform")
    op.drop_table("users", schema="platform")
    op.drop_table("tenants", schema="platform")
