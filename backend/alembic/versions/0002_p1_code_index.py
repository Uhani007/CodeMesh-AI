"""P1 code index tables

Revision ID: 0002_p1_code_index
Revises: 0001_initial
Create Date: 2026-08-13 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

revision = "0002_p1_code_index"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # --- repository_files ---
    op.create_table(
        "repository_files",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column(
            "repository_id",
            sa.Integer(),
            sa.ForeignKey("repositories.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("path", sa.String(1024), nullable=False),
        sa.Column("filename", sa.String(255), nullable=False),
        sa.Column("extension", sa.String(32), nullable=True),
        sa.Column("language", sa.String(64), nullable=True),
        sa.Column("module", sa.String(512), nullable=True),
        sa.Column("size", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("repository_id", "path", name="uq_repo_file_path"),
    )

    # --- repository_functions ---
    op.create_table(
        "repository_functions",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column(
            "repository_id",
            sa.Integer(),
            sa.ForeignKey("repositories.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "file_id",
            sa.Integer(),
            sa.ForeignKey("repository_files.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("start_line", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("end_line", sa.Integer(), nullable=False, server_default="0"),
    )

    # --- repository_classes ---
    op.create_table(
        "repository_classes",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column(
            "repository_id",
            sa.Integer(),
            sa.ForeignKey("repositories.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "file_id",
            sa.Integer(),
            sa.ForeignKey("repository_files.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("start_line", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("end_line", sa.Integer(), nullable=False, server_default="0"),
    )

    # --- code_relationships ---
    op.create_table(
        "code_relationships",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column(
            "repository_id",
            sa.Integer(),
            sa.ForeignKey("repositories.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("source_type", sa.String(32), nullable=False),
        sa.Column("source_id", sa.Integer(), nullable=False),
        sa.Column("target_type", sa.String(32), nullable=False),
        sa.Column("target_id", sa.Integer(), nullable=False),
        sa.Column("target_label", sa.String(512), nullable=True),
        sa.Column("relationship_type", sa.String(64), nullable=False),
        sa.UniqueConstraint(
            "repository_id",
            "source_type",
            "source_id",
            "target_type",
            "target_id",
            "relationship_type",
            name="uq_code_relationship",
        ),
    )

    # --- file_summaries ---
    op.create_table(
        "file_summaries",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column(
            "repository_id",
            sa.Integer(),
            sa.ForeignKey("repositories.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "file_id",
            sa.Integer(),
            sa.ForeignKey("repository_files.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("provider", sa.String(64), nullable=False, server_default="heuristic"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("file_id", name="uq_file_summary"),
    )

    # --- repository_summaries ---
    op.create_table(
        "repository_summaries",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column(
            "repository_id",
            sa.Integer(),
            sa.ForeignKey("repositories.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("scope", sa.String(32), nullable=False, server_default="repository"),
        sa.Column("scope_key", sa.String(512), nullable=True),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("provider", sa.String(64), nullable=False, server_default="heuristic"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )

    # --- security_findings ---
    op.create_table(
        "security_findings",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column(
            "repository_id",
            sa.Integer(),
            sa.ForeignKey("repositories.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "file_id",
            sa.Integer(),
            sa.ForeignKey("repository_files.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column("file_path", sa.String(1024), nullable=True),
        sa.Column("line", sa.Integer(), nullable=True),
        sa.Column("severity", sa.String(16), nullable=False, server_default="low"),
        sa.Column("rule", sa.String(128), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("security_findings")
    op.drop_table("repository_summaries")
    op.drop_table("file_summaries")
    op.drop_table("code_relationships")
    op.drop_table("repository_classes")
    op.drop_table("repository_functions")
    op.drop_table("repository_files")
