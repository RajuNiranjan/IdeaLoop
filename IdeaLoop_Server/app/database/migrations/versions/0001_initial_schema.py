"""Initial IdeaLoop AI schema with pgvector extension.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-08 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import pgvector.sqlalchemy
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0001_initial_schema"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute("CREATE SEQUENCE IF NOT EXISTS idea_code_seq START WITH 1 INCREMENT BY 1")

    # 1. users
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("full_name", sa.String(length=200), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("profile_picture", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("is_verified", sa.Boolean(), server_default="false", nullable=False),
        sa.Column(
            "role",
            sa.Enum("USER", "ADMIN", "SUPERADMIN", name="role", native_enum=False, length=32),
            server_default="USER",
            nullable=False,
        ),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("email", name=op.f("uq_users_email")),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_index("ix_users_email_active", "users", ["email", "is_active"], unique=False)
    op.create_index("ix_users_role", "users", ["role"], unique=False)

    # 2. oauth_accounts
    op.create_table(
        "oauth_accounts",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "provider",
            sa.Enum("google", "microsoft", name="oauthprovider", native_enum=False, length=32),
            nullable=False,
        ),
        sa.Column("provider_subject", sa.String(length=255), nullable=False),
        sa.Column("provider_email", sa.String(length=320), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_oauth_accounts_user_id_users"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_oauth_accounts")),
        sa.UniqueConstraint("provider", "provider_subject", name="uq_oauth_provider_subject"),
    )
    op.create_index("ix_oauth_accounts_user_id", "oauth_accounts", ["user_id"], unique=False)

    # 3. oauth_states
    op.create_table(
        "oauth_states",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("state_hash", sa.String(length=64), nullable=False),
        sa.Column("nonce", sa.String(length=128), nullable=False),
        sa.Column(
            "provider",
            sa.Enum("google", "microsoft", name="oauthprovider", native_enum=False, length=32),
            nullable=False,
        ),
        sa.Column("link_user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("redirect_after", sa.Text(), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["link_user_id"], ["users.id"], name=op.f("fk_oauth_states_link_user_id_users"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_oauth_states")),
        sa.UniqueConstraint("state_hash", name=op.f("uq_oauth_states_state_hash")),
    )
    op.create_index("ix_oauth_states_state_hash", "oauth_states", ["state_hash"], unique=True)
    op.create_index("ix_oauth_states_expires_at", "oauth_states", ["expires_at"], unique=False)

    # 4. refresh_tokens
    op.create_table(
        "refresh_tokens",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("family_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("replaced_by_token_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("user_agent", sa.Text(), nullable=True),
        sa.Column("ip_address", sa.String(length=64), nullable=True),
        sa.ForeignKeyConstraint(["replaced_by_token_id"], ["refresh_tokens.id"], name=op.f("fk_refresh_tokens_replaced_by_token_id_refresh_tokens"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_refresh_tokens_user_id_users"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_refresh_tokens")),
        sa.UniqueConstraint("token_hash", name=op.f("uq_refresh_tokens_token_hash")),
    )
    op.create_index("ix_refresh_tokens_token_hash", "refresh_tokens", ["token_hash"], unique=True)
    op.create_index("ix_refresh_tokens_user_id", "refresh_tokens", ["user_id"], unique=False)
    op.create_index("ix_refresh_tokens_session_id", "refresh_tokens", ["session_id"], unique=False)
    op.create_index("ix_refresh_tokens_family_id", "refresh_tokens", ["family_id"], unique=False)
    op.create_index("ix_refresh_tokens_expires_at", "refresh_tokens", ["expires_at"], unique=False)

    # 5. ideas
    op.create_table(
        "ideas",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("idea_code", sa.String(length=32), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("department", sa.String(length=120), nullable=False),
        sa.Column("expected_impact", sa.Text(), nullable=False),
        sa.Column("submitted_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("assigned_reviewer_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "status",
            sa.Enum(
                "SUBMITTED",
                "UNDER_REVIEW",
                "NEEDS_REVISION",
                "APPROVED",
                "PARKED",
                "IN_IMPLEMENTATION",
                "COMPLETED",
                "REJECTED",
                name="ideastatus",
                native_enum=False,
                length=32,
            ),
            server_default="SUBMITTED",
            nullable=False,
        ),
        sa.Column("latest_overall_score", sa.Float(), nullable=True),
        sa.Column("is_deleted", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("submitted_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["assigned_reviewer_id"], ["users.id"], name=op.f("fk_ideas_assigned_reviewer_id_users"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["submitted_by"], ["users.id"], name=op.f("fk_ideas_submitted_by_users"), ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ideas")),
        sa.UniqueConstraint("idea_code", name=op.f("uq_ideas_idea_code")),
    )
    op.create_index("ix_ideas_idea_code", "ideas", ["idea_code"], unique=True)
    op.create_index("ix_ideas_status_deleted", "ideas", ["status", "is_deleted"], unique=False)
    op.create_index("ix_ideas_department_deleted", "ideas", ["department", "is_deleted"], unique=False)
    op.create_index("ix_ideas_submitted_by", "ideas", ["submitted_by"], unique=False)
    op.create_index("ix_ideas_created_at", "ideas", ["created_at"], unique=False)
    op.create_index("ix_ideas_latest_overall_score", "ideas", ["latest_overall_score"], unique=False)

    # 6. idea_evaluations
    op.create_table(
        "idea_evaluations",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("idea_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("evaluated_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("feasibility_score", sa.Float(), nullable=False),
        sa.Column("business_impact_score", sa.Float(), nullable=False),
        sa.Column("cost_effort_score", sa.Float(), nullable=False),
        sa.Column("strategic_alignment_score", sa.Float(), nullable=False),
        sa.Column("overall_score", sa.Float(), nullable=False),
        sa.Column("feasibility_rationale", sa.Text(), nullable=False),
        sa.Column("business_impact_rationale", sa.Text(), nullable=False),
        sa.Column("cost_effort_rationale", sa.Text(), nullable=False),
        sa.Column("strategic_alignment_rationale", sa.Text(), nullable=False),
        sa.Column("strengths", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("weaknesses", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("risks", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("missing_information", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("weights_used", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("ai_model", sa.String(length=100), nullable=False),
        sa.Column("prompt_version", sa.String(length=50), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("feasibility_score >= 0 AND feasibility_score <= 10", name=op.f("ck_idea_evaluations_feasibility_range")),
        sa.CheckConstraint("business_impact_score >= 0 AND business_impact_score <= 10", name=op.f("ck_idea_evaluations_business_impact_range")),
        sa.CheckConstraint("cost_effort_score >= 0 AND cost_effort_score <= 10", name=op.f("ck_idea_evaluations_cost_effort_range")),
        sa.CheckConstraint("strategic_alignment_score >= 0 AND strategic_alignment_score <= 10", name=op.f("ck_idea_evaluations_strategic_alignment_range")),
        sa.CheckConstraint("overall_score >= 0 AND overall_score <= 100", name=op.f("ck_idea_evaluations_overall_score_range")),
        sa.ForeignKeyConstraint(["evaluated_by"], ["users.id"], name=op.f("fk_idea_evaluations_evaluated_by_users"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["idea_id"], ["ideas.id"], name=op.f("fk_idea_evaluations_idea_id_ideas"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_idea_evaluations")),
    )
    op.create_index("ix_idea_evaluations_idea_created", "idea_evaluations", ["idea_id", "created_at"], unique=False)

    # 7. idea_embeddings
    op.create_table(
        "idea_embeddings",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("idea_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("embedding", pgvector.sqlalchemy.Vector(dim=1536), nullable=False),
        sa.Column("content_hash", sa.String(length=64), nullable=False),
        sa.Column("embedding_model", sa.String(length=100), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["idea_id"], ["ideas.id"], name=op.f("fk_idea_embeddings_idea_id_ideas"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_idea_embeddings")),
        sa.UniqueConstraint("idea_id", name=op.f("uq_idea_embeddings_idea_id")),
    )
    op.create_index("ix_idea_embeddings_idea_id", "idea_embeddings", ["idea_id"], unique=True)
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_idea_embeddings_vector_cosine "
        "ON idea_embeddings USING hnsw (embedding vector_cosine_ops)"
    )

    # 8. idea_relationships
    op.create_table(
        "idea_relationships",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("source_idea_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("target_idea_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "relationship_type",
            sa.Enum(
                "POTENTIAL_DUPLICATE",
                "OVERLAPPING",
                "RELATED",
                "DUPLICATE_OF",
                "MERGED_INTO",
                name="relationshiptype",
                native_enum=False,
                length=32,
            ),
            nullable=False,
        ),
        sa.Column("similarity_score", sa.Float(), nullable=True),
        sa.Column("explanation", sa.Text(), nullable=True),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("source_idea_id <> target_idea_id", name=op.f("ck_idea_relationships_no_self_relationship")),
        sa.CheckConstraint(
            "similarity_score IS NULL OR (similarity_score >= 0 AND similarity_score <= 1)",
            name=op.f("ck_idea_relationships_similarity_score_range"),
        ),
        sa.ForeignKeyConstraint(["created_by"], ["users.id"], name=op.f("fk_idea_relationships_created_by_users"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["source_idea_id"], ["ideas.id"], name=op.f("fk_idea_relationships_source_idea_id_ideas"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["target_idea_id"], ["ideas.id"], name=op.f("fk_idea_relationships_target_idea_id_ideas"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_idea_relationships")),
        sa.UniqueConstraint("source_idea_id", "target_idea_id", "relationship_type", name="uq_idea_rel_pair_type"),
    )
    op.create_index("ix_idea_relationships_source", "idea_relationships", ["source_idea_id"], unique=False)
    op.create_index("ix_idea_relationships_target", "idea_relationships", ["target_idea_id"], unique=False)

    # 9. improvement_suggestions
    op.create_table(
        "improvement_suggestions",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("idea_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("generated_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("mvp_recommendations", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("scope_reduction_suggestions", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("technical_improvements", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("potential_risks", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("edge_cases", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("missing_requirements", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("success_metrics", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("suggested_implementation_approach", sa.Text(), nullable=False),
        sa.Column("ai_model", sa.String(length=100), nullable=False),
        sa.Column("prompt_version", sa.String(length=50), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["generated_by"], ["users.id"], name=op.f("fk_improvement_suggestions_generated_by_users"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["idea_id"], ["ideas.id"], name=op.f("fk_improvement_suggestions_idea_id_ideas"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_improvement_suggestions")),
    )
    op.create_index("ix_improvement_suggestions_idea_created", "improvement_suggestions", ["idea_id", "created_at"], unique=False)

    # 10. idea_comments
    op.create_table(
        "idea_comments",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("idea_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("comment", sa.Text(), nullable=False),
        sa.Column("is_deleted", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["idea_id"], ["ideas.id"], name=op.f("fk_idea_comments_idea_id_ideas"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_idea_comments_user_id_users"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_idea_comments")),
    )
    op.create_index("ix_idea_comments_idea_created", "idea_comments", ["idea_id", "created_at"], unique=False)

    # 11. idea_reviews
    op.create_table(
        "idea_reviews",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("idea_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("reviewer_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "recommendation",
            sa.Enum(
                "APPROVE",
                "REQUEST_REVISION",
                "PARK",
                "REJECT",
                "COMMENT",
                name="reviewrecommendation",
                native_enum=False,
                length=32,
            ),
            nullable=False,
        ),
        sa.Column("feedback", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["idea_id"], ["ideas.id"], name=op.f("fk_idea_reviews_idea_id_ideas"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["reviewer_id"], ["users.id"], name=op.f("fk_idea_reviews_reviewer_id_users"), ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_idea_reviews")),
    )
    op.create_index("ix_idea_reviews_idea_created", "idea_reviews", ["idea_id", "created_at"], unique=False)

    # 12. idea_status_history
    op.create_table(
        "idea_status_history",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("idea_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "previous_status",
            sa.Enum(
                "SUBMITTED",
                "UNDER_REVIEW",
                "NEEDS_REVISION",
                "APPROVED",
                "PARKED",
                "IN_IMPLEMENTATION",
                "COMPLETED",
                "REJECTED",
                name="ideastatus",
                native_enum=False,
                length=32,
            ),
            nullable=True,
        ),
        sa.Column(
            "new_status",
            sa.Enum(
                "SUBMITTED",
                "UNDER_REVIEW",
                "NEEDS_REVISION",
                "APPROVED",
                "PARKED",
                "IN_IMPLEMENTATION",
                "COMPLETED",
                "REJECTED",
                name="ideastatus",
                native_enum=False,
                length=32,
            ),
            nullable=False,
        ),
        sa.Column("changed_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["changed_by"], ["users.id"], name=op.f("fk_idea_status_history_changed_by_users"), ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["idea_id"], ["ideas.id"], name=op.f("fk_idea_status_history_idea_id_ideas"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_idea_status_history")),
    )
    op.create_index("ix_idea_status_history_idea_created", "idea_status_history", ["idea_id", "created_at"], unique=False)

    # 13. implementation_projects
    op.create_table(
        "implementation_projects",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("idea_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("owner_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "NOT_STARTED",
                "IN_PROGRESS",
                "ON_HOLD",
                "COMPLETED",
                "CANCELLED",
                name="projectstatus",
                native_enum=False,
                length=32,
            ),
            server_default="NOT_STARTED",
            nullable=False,
        ),
        sa.Column("start_date", sa.Date(), nullable=True),
        sa.Column("target_completion_date", sa.Date(), nullable=True),
        sa.Column("actual_completion_date", sa.Date(), nullable=True),
        sa.Column("progress_percentage", sa.Float(), server_default="0", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("progress_percentage >= 0 AND progress_percentage <= 100", name=op.f("ck_implementation_projects_progress_range")),
        sa.ForeignKeyConstraint(["idea_id"], ["ideas.id"], name=op.f("fk_implementation_projects_idea_id_ideas"), ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["owner_id"], ["users.id"], name=op.f("fk_implementation_projects_owner_id_users"), ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_implementation_projects")),
        sa.UniqueConstraint("idea_id", name=op.f("uq_implementation_projects_idea_id")),
    )
    op.create_index("ix_impl_projects_status", "implementation_projects", ["status"], unique=False)
    op.create_index("ix_impl_projects_owner", "implementation_projects", ["owner_id"], unique=False)

    # 14. implementation_milestones
    op.create_table(
        "implementation_milestones",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "status",
            sa.Enum(
                "PENDING",
                "IN_PROGRESS",
                "COMPLETED",
                "BLOCKED",
                name="milestonestatus",
                native_enum=False,
                length=32,
            ),
            server_default="PENDING",
            nullable=False,
        ),
        sa.Column("due_date", sa.Date(), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("sequence", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("sequence >= 1", name=op.f("ck_implementation_milestones_sequence_positive")),
        sa.ForeignKeyConstraint(["project_id"], ["implementation_projects.id"], name=op.f("fk_implementation_milestones_project_id_implementation_projects"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_implementation_milestones")),
    )
    op.create_index("ix_impl_milestones_project_seq", "implementation_milestones", ["project_id", "sequence"], unique=False)

    # 15. impact_metrics
    op.create_table(
        "impact_metrics",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("metric_name", sa.String(length=200), nullable=False),
        sa.Column("metric_description", sa.Text(), nullable=True),
        sa.Column("unit", sa.String(length=64), nullable=False),
        sa.Column("baseline_value", sa.Float(), nullable=False),
        sa.Column("planned_value", sa.Float(), nullable=False),
        sa.Column("actual_value", sa.Float(), nullable=True),
        sa.Column("measurement_period", sa.String(length=100), nullable=False),
        sa.Column("recorded_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["project_id"], ["implementation_projects.id"], name=op.f("fk_impact_metrics_project_id_implementation_projects"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["recorded_by"], ["users.id"], name=op.f("fk_impact_metrics_recorded_by_users"), ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_impact_metrics")),
    )
    op.create_index("ix_impact_metrics_project", "impact_metrics", ["project_id"], unique=False)

    # 16. notifications
    op.create_table(
        "notifications",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column(
            "notification_type",
            sa.Enum(
                "IDEA_SUBMITTED",
                "EVALUATION_COMPLETED",
                "DUPLICATE_DETECTED",
                "COMMENT_ADDED",
                "REVIEW_ADDED",
                "IDEA_APPROVED",
                "REVISION_REQUESTED",
                "STATUS_CHANGED",
                "IMPLEMENTATION_ASSIGNED",
                "MILESTONE_COMPLETED",
                name="notificationtype",
                native_enum=False,
                length=50,
            ),
            nullable=False,
        ),
        sa.Column("reference_type", sa.String(length=64), nullable=True),
        sa.Column("reference_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("is_read", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_notifications_user_id_users"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_notifications")),
    )
    op.create_index("ix_notifications_user_read_created", "notifications", ["user_id", "is_read", "created_at"], unique=False)

    # 17. audit_logs
    op.create_table(
        "audit_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("actor_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "action",
            sa.Enum(
                "USER_CREATED",
                "USER_LOGIN",
                "USER_LOGOUT",
                "USER_LOGOUT_ALL",
                "USER_UPDATED",
                "USER_ROLE_CHANGED",
                "USER_STATUS_CHANGED",
                "OAUTH_ACCOUNT_LINKED",
                "TOKEN_REUSE_DETECTED",
                "IDEA_CREATED",
                "IDEA_UPDATED",
                "IDEA_DELETED",
                "IDEA_REVIEWER_ASSIGNED",
                "IDEA_STATUS_CHANGED",
                "IDEA_EVALUATED",
                "IDEA_SUGGESTIONS_GENERATED",
                "IDEA_RELATIONSHIP_CREATED",
                "IDEA_RELATIONSHIP_DELETED",
                "IDEA_MERGED",
                "COMMENT_CREATED",
                "COMMENT_DELETED",
                "REVIEW_CREATED",
                "IMPLEMENTATION_CREATED",
                "IMPLEMENTATION_UPDATED",
                "MILESTONE_CREATED",
                "MILESTONE_UPDATED",
                "IMPACT_METRIC_CREATED",
                "IMPACT_METRIC_UPDATED",
                "CONFIG_UPDATED",
                name="auditaction",
                native_enum=False,
                length=64,
            ),
            nullable=False,
        ),
        sa.Column("entity_type", sa.String(length=64), nullable=False),
        sa.Column("entity_id", sa.String(length=64), nullable=True),
        sa.Column("before_state", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("after_state", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("metadata_info", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("ip_address", sa.String(length=64), nullable=True),
        sa.Column("request_id", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["actor_id"], ["users.id"], name=op.f("fk_audit_logs_actor_id_users"), ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_audit_logs")),
    )
    op.create_index("ix_audit_logs_actor_created", "audit_logs", ["actor_id", "created_at"], unique=False)
    op.create_index("ix_audit_logs_entity", "audit_logs", ["entity_type", "entity_id"], unique=False)
    op.create_index("ix_audit_logs_action_created", "audit_logs", ["action", "created_at"], unique=False)

    # 18. app_configurations
    op.create_table(
        "app_configurations",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("key", sa.String(length=120), nullable=False),
        sa.Column("value", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("updated_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["updated_by"], ["users.id"], name=op.f("fk_app_configurations_updated_by_users"), ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_app_configurations")),
        sa.UniqueConstraint("key", name=op.f("uq_app_configurations_key")),
    )
    op.create_index("ix_app_configurations_key", "app_configurations", ["key"], unique=True)


def downgrade() -> None:
    op.drop_table("app_configurations")
    op.drop_table("audit_logs")
    op.drop_table("notifications")
    op.drop_table("impact_metrics")
    op.drop_table("implementation_milestones")
    op.drop_table("implementation_projects")
    op.drop_table("idea_status_history")
    op.drop_table("idea_reviews")
    op.drop_table("idea_comments")
    op.drop_table("improvement_suggestions")
    op.drop_table("idea_relationships")
    op.drop_table("idea_embeddings")
    op.drop_table("idea_evaluations")
    op.drop_table("ideas")
    op.drop_table("refresh_tokens")
    op.drop_table("oauth_states")
    op.drop_table("oauth_accounts")
    op.drop_table("users")
    op.execute("DROP SEQUENCE IF EXISTS idea_code_seq")
