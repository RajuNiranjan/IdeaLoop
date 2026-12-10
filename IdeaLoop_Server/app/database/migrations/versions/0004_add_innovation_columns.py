"""Add innovation_score and innovation_rationale to idea_evaluations.

Revision ID: 0004_add_innovation_columns
Revises: 30e0319b378f
Create Date: 2026-12-10
"""

from typing import Sequence, Union

from alembic import op

revision: str = "0004_add_innovation_columns"
down_revision: Union[str, Sequence[str], None] = "30e0319b378f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE idea_evaluations "
        "ADD COLUMN IF NOT EXISTS innovation_score DOUBLE PRECISION, "
        "ADD COLUMN IF NOT EXISTS innovation_rationale TEXT;"
    )


def downgrade() -> None:
    op.execute(
        "ALTER TABLE idea_evaluations "
        "DROP COLUMN IF EXISTS innovation_rationale, "
        "DROP COLUMN IF EXISTS innovation_score;"
    )
