"""Add draft_sections and draft_finalized_at to cases

Revision ID: e1a2b3c4d5e6
Revises: d525c776e08b
Create Date: 2026-05-13 12:00:00.000000

PURPOSE:
  Implements the Single Source of Truth document pipeline.
  draft_sections: stores the finalized 8-section AI draft JSON (immutable after first set).
  draft_finalized_at: timestamp of last successful AI generation.
  PDF export reads ONLY from draft_sections — never re-runs template logic.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'e1a2b3c4d5e6'
down_revision: Union[str, Sequence[str], None] = 'd525c776e08b'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add draft_sections (JSON) and draft_finalized_at (timestamptz) to cases table."""
    op.add_column(
        'cases',
        sa.Column('draft_sections', postgresql.JSON(astext_type=sa.Text()), nullable=True)
    )
    op.add_column(
        'cases',
        sa.Column('draft_finalized_at', sa.DateTime(timezone=True), nullable=True)
    )


def downgrade() -> None:
    """Remove draft_sections and draft_finalized_at from cases table."""
    op.drop_column('cases', 'draft_finalized_at')
    op.drop_column('cases', 'draft_sections')
