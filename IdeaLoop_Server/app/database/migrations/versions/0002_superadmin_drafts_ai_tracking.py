"""Add idea drafts/sharing fields and AI workflow/execution tracking tables.

Revision ID: 0002_superadmin_drafts_ai
Revises: 0001_initial_schema
Create Date: 2026-12-09
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002_superadmin_drafts_ai"
down_revision: str | None = "0001_initial_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "ideas",
        sa.Column("is_shared", sa.Boolean(), server_default="false", nullable=False),
    )
    op.alter_column(
        "ideas",
        "submitted_at",
        existing_type=sa.DateTime(timezone=True),
        nullable=True,
        existing_server_default=sa.text("now()"),
    )

    op.create_table(
        "ai_workflow_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("idea_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("triggered_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("trigger_type", sa.String(length=32), nullable=False, server_default="AUTO_ON_SUBMIT"),
        sa.Column(
            "status",
            sa.Enum(
                "NOT_STARTED",
                "PENDING",
                "RUNNING",
                "COMPLETED",
                "PARTIAL",
                "FAILED",
                name="aiworkflowstatus",
                native_enum=False,
                length=32,
            ),
            server_default="PENDING",
            nullable=False,
        ),
        sa.Column("orchestration_strategy", sa.String(length=32), nullable=False, server_default="fallback"),
        sa.Column("steps_completed", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("steps_failed", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("providers_used", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("results_summary", sa.JSON(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["idea_id"], ["ideas.id"], name=op.f("fk_ai_workflow_runs_idea_id_ideas"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["triggered_by"], ["users.id"], name=op.f("fk_ai_workflow_runs_triggered_by_users"), ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ai_workflow_runs")),
    )
    op.create_index("ix_ai_workflow_runs_idea_id", "ai_workflow_runs", ["idea_id"], unique=False)
    op.create_index("ix_ai_workflow_runs_status", "ai_workflow_runs", ["status"], unique=False)
    op.create_index("ix_ai_workflow_runs_created_at", "ai_workflow_runs", ["created_at"], unique=False)

    op.create_table(
        "ai_execution_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("workflow_run_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("idea_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("provider", sa.String(length=50), nullable=False),
        sa.Column("model", sa.String(length=120), nullable=False),
        sa.Column("operation", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("latency_ms", sa.Integer(), nullable=True),
        sa.Column("tokens_used", sa.Integer(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["idea_id"], ["ideas.id"], name=op.f("fk_ai_execution_logs_idea_id_ideas"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["workflow_run_id"], ["ai_workflow_runs.id"], name=op.f("fk_ai_execution_logs_workflow_run_id_ai_workflow_runs"), ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ai_execution_logs")),
    )
    op.create_index("ix_ai_execution_logs_provider", "ai_execution_logs", ["provider"], unique=False)
    op.create_index("ix_ai_execution_logs_idea_id", "ai_execution_logs", ["idea_id"], unique=False)
    op.create_index("ix_ai_execution_logs_created_at", "ai_execution_logs", ["created_at"], unique=False)
    op.create_index("ix_ai_execution_logs_status", "ai_execution_logs", ["status"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_ai_execution_logs_status", table_name="ai_execution_logs")
    op.drop_index("ix_ai_execution_logs_created_at", table_name="ai_execution_logs")
    op.drop_index("ix_ai_execution_logs_idea_id", table_name="ai_execution_logs")
    op.drop_index("ix_ai_execution_logs_provider", table_name="ai_execution_logs")
    op.drop_table("ai_execution_logs")

    op.drop_index("ix_ai_workflow_runs_created_at", table_name="ai_workflow_runs")
    op.drop_index("ix_ai_workflow_runs_status", table_name="ai_workflow_runs")
    op.drop_index("ix_ai_workflow_runs_idea_id", table_name="ai_workflow_runs")
    op.drop_table("ai_workflow_runs")

    op.alter_column(
        "ideas",
        "submitted_at",
        existing_type=sa.DateTime(timezone=True),
        nullable=False,
        existing_server_default=sa.text("now()"),
    )
    op.drop_column("ideas", "is_shared")
