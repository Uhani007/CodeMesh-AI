"""Add lifecycle timestamps to analysis_jobs

Revision ID: 0004_job_timestamps
Revises: 0003_repo_github_fields
Create Date: 2026-08-13 00:02:00.000000
"""
from alembic import op
import sqlalchemy as sa

revision = "0004_job_timestamps"
down_revision = "0003_repo_github_fields"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("analysis_jobs", sa.Column("started_at", sa.DateTime(), nullable=True))
    op.add_column("analysis_jobs", sa.Column("completed_at", sa.DateTime(), nullable=True))
    op.add_column("analysis_jobs", sa.Column("error_traceback", sa.Text(), nullable=True))
    # Add index on repository_id (was missing from initial migration)
    op.create_index("ix_analysis_jobs_repository_id", "analysis_jobs", ["repository_id"])


def downgrade() -> None:
    op.drop_index("ix_analysis_jobs_repository_id", table_name="analysis_jobs")
    op.drop_column("analysis_jobs", "error_traceback")
    op.drop_column("analysis_jobs", "completed_at")
    op.drop_column("analysis_jobs", "started_at")
