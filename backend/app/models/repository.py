from datetime import datetime
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base


class Repository(Base):
    __tablename__ = "repositories"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id"), nullable=False)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    # GitHub integration fields
    github_repo_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    default_branch: Mapped[str | None] = mapped_column(String(255), nullable=True, default="main")
    is_private: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Analysis state tracking
    last_analyzed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    # idle | running | completed | failed
    analysis_status: Mapped[str | None] = mapped_column(String(32), nullable=True, default="idle")

    organization = relationship("Organization", back_populates="repositories")
    owner = relationship("User", back_populates="repositories")
    analysis_jobs = relationship("AnalysisJob", back_populates="repository", cascade="all, delete-orphan")
