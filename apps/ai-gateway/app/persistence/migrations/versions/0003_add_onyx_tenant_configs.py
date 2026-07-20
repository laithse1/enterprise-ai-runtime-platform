"""add onyx tenant configs

Revision ID: 0003
Revises: 0002
Create Date: 2026-07-19
"""

from alembic import op
import sqlalchemy as sa

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "onyx_tenant_configs",
        sa.Column("tenant_id", sa.String(length=64), primary_key=True),
        sa.Column("base_url", sa.String(length=512), nullable=True),
        sa.Column("api_key_secret_ref", sa.String(length=512), nullable=True),
        sa.Column("document_sets_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("source_types_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("deep_research_enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("is_enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("onyx_tenant_configs")
