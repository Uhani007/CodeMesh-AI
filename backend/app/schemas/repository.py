from pydantic import BaseModel, Field


class RepositoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    organization_id: int
    url: str | None = None
    description: str | None = None


class RepositoryRead(BaseModel):
    id: int
    name: str
    organization_id: int
    owner_id: int
    url: str | None = None
    description: str | None = None

    model_config = {"from_attributes": True}


class AnalysisJobRead(BaseModel):
    id: int
    repository_id: int
    status: str
    message: str | None = None

    model_config = {"from_attributes": True}
