"""Pydantic schemas for AI chat requests and responses."""
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """Request body for the AI Q&A endpoint."""
    repository_id: int = Field(description="The repository to query against.")
    message: str = Field(
        min_length=1,
        max_length=4000,
        description="Developer's natural-language question about the codebase.",
    )


class ContextFile(BaseModel):
    """A file that was used as context for the AI answer."""
    path: str
    language: str | None = None
    relevance_reason: str   # why this file was chosen (e.g. "matched 'auth' in path")


class ChatResponse(BaseModel):
    """Response from the AI Q&A endpoint."""
    answer: str
    context_files: list[ContextFile]   # files surfaced as relevant context
    provider: str                       # "heuristic" | "openai" | "ollama"
