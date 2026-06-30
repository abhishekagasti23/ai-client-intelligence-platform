"""M3 Business Discovery — creates businesses and scraping_jobs tables.

Revision ID: m3_business_discovery
Revises: 
Create Date: 2024-06-01 12:00:00.000000
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "m3_business_discovery"
down_revision = "0001"  # Set to previous migration if one exists
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── businesses table ───────────────────────────────────────────────────────
    op.create_table(
        "businesses",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text("'00000000-0000-0000-0000-000000000001'")),

        # Core classification
        sa.Column("name", sa.Text, nullable=False),
        sa.Column("category", sa.Text, nullable=False),
        sa.Column("sub_category", sa.Text, nullable=True),
        sa.Column("google_place_id", sa.Text, nullable=True, unique=True),

        # Contact
        sa.Column("phone", postgresql.ARRAY(sa.Text), nullable=True),
        sa.Column("whatsapp", sa.Text, nullable=True),
        sa.Column("email", postgresql.ARRAY(sa.Text), nullable=True),

        # Location
        sa.Column("website", sa.Text, nullable=True),
        sa.Column("address", sa.Text, nullable=True),
        sa.Column("pin", sa.String(10), nullable=True),
        sa.Column("city", sa.Text, nullable=False),
        sa.Column("district", sa.Text, nullable=True),
        sa.Column("state", sa.Text, nullable=True),
        sa.Column("country", sa.Text, nullable=False, server_default="IN"),
        sa.Column("lat", sa.Numeric(10, 8), nullable=True),
        sa.Column("lng", sa.Numeric(11, 8), nullable=True),

        # Business profile
        sa.Column("rating", sa.Numeric(2, 1), nullable=True),
        sa.Column("review_count", sa.Integer, nullable=True),
        sa.Column("working_hours", postgresql.JSONB, nullable=False, server_default="{}"),
        sa.Column("photos", postgresql.ARRAY(sa.Text), nullable=True),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("services", postgresql.ARRAY(sa.Text), nullable=True),
        sa.Column("social_links", postgresql.JSONB, nullable=False, server_default="{}"),

        # Discovery metadata
        sa.Column("source", sa.Text, nullable=False),
        sa.Column("source_url", sa.Text, nullable=True),
        sa.Column("source_listing_id", sa.Text, nullable=True),
        sa.Column("fingerprint", sa.Text, nullable=False, unique=True),

        # Pipeline state
        sa.Column("status", sa.String(50), nullable=False, server_default="discovered"),

        # AI audit
        sa.Column("website_audit", postgresql.JSONB, nullable=False, server_default="{}"),
        sa.Column("audit_pdf_path", sa.Text, nullable=True),

        # Soft delete
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),

        # Audit timestamps
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),

        # Constraints
        sa.CheckConstraint(
            """status IN (
                'discovered','validated','enriched','audited','scored',
                'outreach_queued','outreach_sent','opened','replied',
                'interested','meeting_scheduled','meeting_done',
                'proposal_sent','negotiation','won','onboarding',
                'active_client','disqualified','lost','opted_out'
            )""",
            name="ck_businesses_status",
        ),
    )

    # Indexes for businesses
    op.create_index("idx_biz_city_cat", "businesses", ["city", "category"])
    op.create_index("idx_biz_status", "businesses", ["status"])
    op.create_index("idx_biz_source", "businesses", ["source"])
    op.create_index("idx_biz_fingerprint", "businesses", ["fingerprint"])
    op.create_index("idx_biz_tenant", "businesses", ["tenant_id"])
    op.create_index("idx_biz_deleted_at", "businesses", ["deleted_at"])

    # BRIN index for created_at (efficient range scans on append-only data)
    op.execute(
        "CREATE INDEX idx_biz_created_brin ON businesses USING BRIN (created_at)"
    )

    # GIST index for geospatial queries (conditional — only where lat/lng present)
    op.execute(
        "CREATE INDEX idx_biz_geo ON businesses USING GIST "
        "(point(lng::float8, lat::float8)) "
        "WHERE lat IS NOT NULL AND lng IS NOT NULL"
    )

    # Auto-update trigger for updated_at
    op.execute("""
        CREATE OR REPLACE FUNCTION update_updated_at_column()
        RETURNS TRIGGER AS $$
        BEGIN
            NEW.updated_at = NOW();
            RETURN NEW;
        END;
        $$ language 'plpgsql';
    """)
    op.execute("""
        CREATE TRIGGER businesses_updated_at
            BEFORE UPDATE ON businesses
            FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
    """)

    # RLS (schema only; not activated until Phase 2)
    op.execute("ALTER TABLE businesses ENABLE ROW LEVEL SECURITY")
    op.execute("""
        CREATE POLICY tenant_isolation ON businesses
            USING (tenant_id = current_setting('app.tenant_id', true)::UUID)
    """)

    # ── scraping_jobs table ────────────────────────────────────────────────────
    op.create_table(
        "scraping_jobs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text("'00000000-0000-0000-0000-000000000001'")),

        # Job specification
        sa.Column("city", sa.Text, nullable=False),
        sa.Column("niche", sa.Text, nullable=False),
        sa.Column("sources", postgresql.ARRAY(sa.Text), nullable=False),
        sa.Column("max_results", sa.Integer, nullable=False, server_default="500"),
        sa.Column("initiated_by", postgresql.UUID(as_uuid=True), nullable=True),

        # Execution state
        sa.Column("status", sa.String(50), nullable=False, server_default="queued"),

        # Progress counters
        sa.Column("total_discovered", sa.Integer, nullable=False, server_default="0"),
        sa.Column("total_validated", sa.Integer, nullable=False, server_default="0"),
        sa.Column("total_duplicates", sa.Integer, nullable=False, server_default="0"),
        sa.Column("total_failed", sa.Integer, nullable=False, server_default="0"),
        sa.Column("current_source", sa.Text, nullable=True),
        sa.Column("current_page", sa.Integer, nullable=False, server_default="0"),

        # Timing
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),

        # Audit timestamps
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),

        # Error details
        sa.Column("error_message", sa.Text, nullable=True),
        sa.Column("error_traceback", sa.Text, nullable=True),
        sa.Column("metadata", postgresql.JSONB, nullable=False, server_default="{}"),

        # Constraint
        sa.CheckConstraint(
            "status IN ('queued','running','completed','failed','cancelled','partial')",
            name="ck_scraping_jobs_status",
        ),
    )

    op.create_index("idx_jobs_status", "scraping_jobs", ["status"])
    op.create_index("idx_jobs_city_niche", "scraping_jobs", ["city", "niche"])
    op.create_index("idx_jobs_tenant", "scraping_jobs", ["tenant_id"])
    op.execute(
        "CREATE INDEX idx_jobs_created_brin ON scraping_jobs USING BRIN (created_at)"
    )
    op.execute("""
        CREATE TRIGGER scraping_jobs_updated_at
            BEFORE UPDATE ON scraping_jobs
            FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
    """)


def downgrade() -> None:
    # Drop in reverse order
    op.execute("DROP TRIGGER IF EXISTS scraping_jobs_updated_at ON scraping_jobs")
    op.drop_table("scraping_jobs")

    op.execute("DROP POLICY IF EXISTS tenant_isolation ON businesses")
    op.execute("DROP TRIGGER IF EXISTS businesses_updated_at ON businesses")
    op.drop_index("idx_biz_geo", table_name="businesses")
    op.drop_index("idx_biz_created_brin", table_name="businesses")
    op.drop_table("businesses")

    op.execute("DROP FUNCTION IF EXISTS update_updated_at_column()")
