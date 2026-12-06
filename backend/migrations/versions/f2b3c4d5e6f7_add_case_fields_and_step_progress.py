"""Add missing case intake fields and case_step_progress table

Revision ID: f2b3c4d5e6f7
Revises: e1a2b3c4d5e6
Create Date: 2026-12-06 19:45:00.000000

PURPOSE:
  Brings fresh PostgreSQL databases in sync with the Case and CaseStepProgress
  ORM models:
    - Adds location, complainant_name, company_name, evidence, relief_sought,
      and raw_data columns to cases (idempotently).
    - Creates the case_step_progress table for Legal GPS step persistence.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "f2b3c4d5e6f7"
down_revision: Union[str, Sequence[str], None] = "e1a2b3c4d5e6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


_CASE_COLUMNS = [
    ("location", sa.String()),
    ("complainant_name", sa.String()),
    ("company_name", sa.String()),
    ("evidence", sa.String()),
    ("relief_sought", sa.String()),
    ("raw_data", sa.JSON()),
]


def upgrade() -> None:
    """Add missing Case columns and CaseStepProgress table if absent."""
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    existing_case_cols = {col["name"] for col in inspector.get_columns("cases")}
    for col_name, col_type in _CASE_COLUMNS:
        if col_name not in existing_case_cols:
            op.add_column("cases", sa.Column(col_name, col_type, nullable=True))

    existing_tables = set(inspector.get_table_names())
    if "case_step_progress" not in existing_tables:
        op.create_table(
            "case_step_progress",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("case_id", sa.Integer(), nullable=False),
            sa.Column("step_number", sa.Integer(), nullable=False),
            sa.Column("status", sa.String(), nullable=False, server_default="pending"),
            sa.Column(
                "updated_at",
                sa.DateTime(timezone=True),
                server_default=sa.text("(CURRENT_TIMESTAMP)"),
                nullable=True,
            ),
            sa.ForeignKeyConstraint(["case_id"], ["cases.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("case_id", "step_number", name="uq_case_step"),
        )
        op.create_index(
            op.f("ix_case_step_progress_id"),
            "case_step_progress",
            ["id"],
            unique=False,
        )
        op.create_index(
            op.f("ix_case_step_progress_case_id"),
            "case_step_progress",
            ["case_id"],
            unique=False,
        )


def downgrade() -> None:
    """Revert missing Case columns and CaseStepProgress table."""
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    existing_tables = set(inspector.get_table_names())
    if "case_step_progress" in existing_tables:
        op.drop_index(op.f("ix_case_step_progress_case_id"), table_name="case_step_progress")
        op.drop_index(op.f("ix_case_step_progress_id"), table_name="case_step_progress")
        op.drop_table("case_step_progress")

    existing_case_cols = {col["name"] for col in inspector.get_columns("cases")}
    for col_name, _ in reversed(_CASE_COLUMNS):
        if col_name in existing_case_cols:
            op.drop_column("cases", col_name)
