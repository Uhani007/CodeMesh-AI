"""Pydantic schemas for code-index read operations and graph visualization."""
from datetime import datetime

from pydantic import BaseModel


# ---------------------------------------------------------------------------
# Files
# ---------------------------------------------------------------------------

class FileRead(BaseModel):
    """A single indexed source file."""
    id: int
    repository_id: int
    path: str
    filename: str
    extension: str | None = None
    language: str | None = None
    module: str | None = None
    size: int
    created_at: datetime

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Functions & Classes
# ---------------------------------------------------------------------------

class FunctionRead(BaseModel):
    id: int
    repository_id: int
    file_id: int
    name: str
    start_line: int
    end_line: int

    model_config = {"from_attributes": True}


class ClassRead(BaseModel):
    id: int
    repository_id: int
    file_id: int
    name: str
    start_line: int
    end_line: int

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Graph
# ---------------------------------------------------------------------------

class GraphNode(BaseModel):
    """A node in the dependency graph (one per indexed file)."""
    id: str          # "file-{file_id}"
    label: str       # short filename, e.g. "auth.py"
    path: str        # full relative path
    language: str | None = None
    module: str | None = None
    # Precomputed stats shown as tooltips
    function_count: int = 0
    class_count: int = 0


class GraphEdge(BaseModel):
    """A directed edge between two graph nodes."""
    id: str          # "edge-{source_id}-{target_id}-{type}"
    source: str      # node id
    target: str      # node id
    relationship_type: str   # "imports" | "calls" | "inherits"
    target_label: str | None = None   # for unresolved external imports


class GraphResponse(BaseModel):
    """Full dependency graph for a repository."""
    repository_id: int
    nodes: list[GraphNode]
    edges: list[GraphEdge]
    # Summary counters for the overview panel
    total_files: int
    total_functions: int
    total_classes: int
    total_relationships: int


# ---------------------------------------------------------------------------
# Security Findings
# ---------------------------------------------------------------------------

class SecurityFindingRead(BaseModel):
    id: int
    repository_id: int
    file_id: int | None = None
    file_path: str | None = None
    line: int | None = None
    severity: str       # "high" | "medium" | "low"
    rule: str
    explanation: str
    created_at: datetime

    model_config = {"from_attributes": True}


class SecuritySummary(BaseModel):
    """Aggregate security findings for a repository."""
    repository_id: int
    high_count: int
    medium_count: int
    low_count: int
    total_count: int
    findings: list[SecurityFindingRead]


# ---------------------------------------------------------------------------
# Repository Overview (stats card)
# ---------------------------------------------------------------------------

class RepositoryOverview(BaseModel):
    """High-level stats shown on the dashboard / onboarding screen."""
    repository_id: int
    file_count: int
    function_count: int
    class_count: int
    relationship_count: int
    language_breakdown: dict[str, int]   # {"Python": 42, "TypeScript": 18}
    top_files: list[FileRead]            # recommended starting files (most connections)
    summary: str | None = None           # AI-generated repo summary text
