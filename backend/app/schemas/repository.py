from datetime import datetime

from pydantic import BaseModel, Field


class RepositoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    organization_id: int
    url: str | None = None
    description: str | None = None
    # Optional: caller can hint the branch; defaults to "main" if omitted.
    default_branch: str | None = "main"


class RepositoryRead(BaseModel):
    id: int
    name: str
    organization_id: int
    owner_id: int
    url: str | None = None
    description: str | None = None
    # GitHub integration
    github_repo_id: int | None = None
    default_branch: str | None = None
    is_private: bool = False
    # Analysis state
    last_analyzed_at: datetime | None = None
    analysis_status: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class AnalysisJobRead(BaseModel):
    id: int
    repository_id: int
    status: str
    message: str | None = None
    created_at: datetime
    started_at: datetime | None = None
    completed_at: datetime | None = None

    model_config = {"from_attributes": True}

