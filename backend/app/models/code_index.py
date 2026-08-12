"""P1 indexed code models.

These store the result of real repository analysis: files, functions,
classes, imports and detected relationships. Everything is scoped to a
repository (which is scoped to an organization) for multi-tenancy.
"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class RepositoryFile(Base):
    __tablename__ = "repository_files"
    __table_args__ = (
        # Prevent duplicate file rows when analysis is re-run.
        UniqueConstraint("repository_id", "path", name="uq_repo_file_path"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    repository_id: Mapped[int] = mapped_column(
        ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False, index=True
    )
    path: Mapped[str] = mapped_column(String(1024), nullable=False)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    extension: Mapped[str | None] = mapped_column(String(32), nullable=True)
    language: Mapped[str | None] = mapped_column(String(64), nullable=True)
    module: Mapped[str | None] = mapped_column(String(512), nullable=True)
    size: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    functions = relationship(
        "RepositoryFunction", back_populates="file", cascade="all, delete-orphan"
    )
    classes = relationship(
        "RepositoryClass", back_populates="file", cascade="all, delete-orphan"
    )
    summary = relationship(
        "FileSummary", back_populates="file", uselist=False, cascade="all, delete-orphan"
    )


class RepositoryFunction(Base):
    __tablename__ = "repository_functions"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    repository_id: Mapped[int] = mapped_column(
        ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False, index=True
    )
    file_id: Mapped[int] = mapped_column(
        ForeignKey("repository_files.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    start_line: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    end_line: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    file = relationship("RepositoryFile", back_populates="functions")


class RepositoryClass(Base):
    __tablename__ = "repository_classes"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    repository_id: Mapped[int] = mapped_column(
        ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False, index=True
    )
    file_id: Mapped[int] = mapped_column(
        ForeignKey("repository_files.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    start_line: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    end_line: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    file = relationship("RepositoryFile", back_populates="classes")


class CodeRelationship(Base):
    __tablename__ = "code_relationships"
    __table_args__ = (
        # Prevent duplicate edges when analysis is re-run.
        UniqueConstraint(
            "repository_id",
            "source_type",
            "source_id",
            "target_type",
            "target_id",
            "relationship_type",
            name="uq_code_relationship",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    repository_id: Mapped[int] = mapped_column(
        ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False, index=True
    )
    source_type: Mapped[str] = mapped_column(String(32), nullable=False)
    source_id: Mapped[int] = mapped_column(Integer, nullable=False)
    target_type: Mapped[str] = mapped_column(String(32), nullable=False)
    target_id: Mapped[int] = mapped_column(Integer, nullable=False)
    # Human-readable label for the target (e.g. an unresolved import module).
    target_label: Mapped[str | None] = mapped_column(String(512), nullable=True)
    relationship_type: Mapped[str] = mapped_column(String(64), nullable=False)

