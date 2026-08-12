"""Add GitHub integration fields to repositories

Revision ID: 0003_repo_github_fields
Revises: 0002_p1_code_index
Create Date: 2026-08-13 00:01:00.000000
"""
from alembic import op
import sqlalchemy as sa

revision = "0003_repo_github_fields"
down_revision = "0002_p1_code_index"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("repositories", sa.Column("github_repo_id", sa.Integer(), nullable=True))
    op.add_column(
        "repositories",
        sa.Column("default_branch", sa.String(255), nullable=True, server_default="main"),
    )
    op.add_column(
        "repositories",
        sa.Column("is_private", sa.Boolean(), nullable=False, server_default="false"),
    )
    op.add_column("repositories", sa.Column("last_analyzed_at", sa.DateTime(), nullable=True))
    op.add_column(
        "repositories",
        sa.Column("analysis_status", sa.String(32), nullable=True, server_default="idle"),
    )


def downgrade() -> None:
    op.drop_column("repositories", "analysis_status")
    op.drop_column("repositories", "last_analyzed_at")
    op.drop_column("repositories", "is_private")
    op.drop_column("repositories", "default_branch")
    op.drop_column("repositories", "github_repo_id")
