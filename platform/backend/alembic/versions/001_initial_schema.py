"""Initial schema — 4 tables + pgcrypto + default reviewer.

Revision ID: 001
Revises:
Create Date: 2026-05-25
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB, UUID

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Enable pgcrypto for gen_random_uuid()
    op.execute('CREATE EXTENSION IF NOT EXISTS "pgcrypto"')

    # traces
    op.create_table(
        "traces",
        sa.Column("trace_id", UUID(as_uuid=True), primary_key=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="success"),
        sa.Column("user_query", sa.Text, nullable=True),
        sa.Column("final_response", sa.Text, nullable=True),
        sa.Column("app_name", sa.Text, nullable=True),
        sa.Column("metadata", JSONB, nullable=False, server_default="{}"),
        sa.Column("spans", JSONB, nullable=False),
        sa.Column(
            "annotation_status",
            sa.String(20),
            nullable=False,
            server_default="unannotated",
        ),
        sa.Column(
            "ingested_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
    )
    op.create_index("ix_traces_queue", "traces", ["annotation_status", "ingested_at"])
    op.create_index("ix_traces_app_name", "traces", ["app_name"])

    # annotations
    op.create_table(
        "annotations",
        sa.Column(
            "annotation_id",
            UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "trace_id",
            UUID(as_uuid=True),
            sa.ForeignKey("traces.trace_id"),
            nullable=False,
        ),
        sa.Column("reviewer_id", sa.String(100), nullable=False),
        sa.Column("verdict", sa.String(20), nullable=False),
        sa.Column("dimensions", JSONB, nullable=False, server_default="{}"),
        sa.Column("freeform_comment", sa.Text, nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
    )
    op.create_index("ix_annotations_trace_id", "annotations", ["trace_id"])

    # reviewers
    op.create_table(
        "reviewers",
        sa.Column("reviewer_id", sa.String(100), primary_key=True),
        sa.Column("display_name", sa.String(200), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
    )

    # audit_log
    op.create_table(
        "audit_log",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column("actor", sa.String(100), nullable=False),
        sa.Column("action", sa.String(50), nullable=False),
        sa.Column("entity_id", sa.Text, nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
    )

    # Seed default reviewer
    op.execute(
        "INSERT INTO reviewers (reviewer_id, display_name) "
        "VALUES ('default-reviewer', 'Default Reviewer')"
    )


def downgrade() -> None:
    op.drop_table("audit_log")
    op.drop_table("annotations")
    op.drop_table("reviewers")
    op.drop_table("traces")
    op.execute('DROP EXTENSION IF EXISTS "pgcrypto"')
