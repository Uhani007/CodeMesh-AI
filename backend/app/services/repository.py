"""Repository service layer — all DB query helpers for analysis results.

All functions in this module receive a SQLAlchemy Session and a
repository_id. They never check permissions (that is the API layer's job).
They are purely data-access helpers that the API routes, the analysis
runner, and the AI service all call into.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import (
    AnalysisJob,
    CodeRelationship,
    Repository,
    RepositoryClass,
    RepositoryFile,
    RepositoryFunction,
)
from app.models.ai_analysis import FileSummary, RepositorySummary, SecurityFinding
from app.schemas.code_index import (
    FileRead,
    GraphEdge,
    GraphNode,
    GraphResponse,
    RepositoryOverview,
    SecurityFindingRead,
    SecuritySummary,
)


# ---------------------------------------------------------------------------
# File queries
# ---------------------------------------------------------------------------

def get_repo_files(db: Session, repository_id: int) -> list[RepositoryFile]:
    """Return all indexed files for a repository, ordered by path."""
    return (
        db.query(RepositoryFile)
        .filter(RepositoryFile.repository_id == repository_id)
        .order_by(RepositoryFile.path)
        .all()
    )


def get_repo_functions(
    db: Session, repository_id: int, file_id: int | None = None
) -> list[RepositoryFunction]:
    """Return all functions for a repository, optionally filtered by file."""
    q = db.query(RepositoryFunction).filter(
        RepositoryFunction.repository_id == repository_id
    )
    if file_id is not None:
        q = q.filter(RepositoryFunction.file_id == file_id)
    return q.order_by(RepositoryFunction.name).all()


def get_repo_classes(
    db: Session, repository_id: int, file_id: int | None = None
) -> list[RepositoryClass]:
    """Return all classes for a repository, optionally filtered by file."""
    q = db.query(RepositoryClass).filter(
        RepositoryClass.repository_id == repository_id
    )
    if file_id is not None:
        q = q.filter(RepositoryClass.file_id == file_id)
    return q.order_by(RepositoryClass.name).all()


# ---------------------------------------------------------------------------
# Graph query
# ---------------------------------------------------------------------------

def get_repo_graph(db: Session, repository_id: int) -> GraphResponse:
    """Build the full dependency graph for a repository.

    Each RepositoryFile becomes a GraphNode.
    Each CodeRelationship where source_type='file' becomes a GraphEdge.
    """
    files = get_repo_files(db, repository_id)
    relationships = (
        db.query(CodeRelationship)
        .filter(CodeRelationship.repository_id == repository_id)
        .all()
    )

    # Count functions/classes per file for tooltip display.
    func_counts: Counter[int] = Counter(
        row.file_id
        for row in db.query(RepositoryFunction.file_id)
        .filter(RepositoryFunction.repository_id == repository_id)
        .all()
    )
    class_counts: Counter[int] = Counter(
        row.file_id
        for row in db.query(RepositoryClass.file_id)
        .filter(RepositoryClass.repository_id == repository_id)
        .all()
    )

    file_map = {f.id: f for f in files}

    nodes = [
        GraphNode(
            id=f"file-{f.id}",
            label=f.filename,
            path=f.path,
            language=f.language,
            module=f.module,
            function_count=func_counts[f.id],
            class_count=class_counts[f.id],
        )
        for f in files
    ]

    edges: list[GraphEdge] = []
    for rel in relationships:
        # Only emit edges between known files; unresolved imports get target_label.
        if rel.source_type == "file":
            source_node = f"file-{rel.source_id}"
            if rel.target_type == "file" and rel.target_id in file_map:
                target_node = f"file-{rel.target_id}"
            elif rel.target_label:
                # External / unresolved import — create a synthetic external node id.
                target_node = f"external-{rel.target_label}"
                # Add a synthetic external node if not already present.
                synthetic_id = target_node
                if not any(n.id == synthetic_id for n in nodes):
                    nodes.append(
                        GraphNode(
                            id=synthetic_id,
                            label=rel.target_label,
                            path=rel.target_label,
                            language=None,
                            module=rel.target_label,
                        )
                    )
            else:
                continue

            edges.append(
                GraphEdge(
                    id=f"edge-{rel.source_id}-{rel.target_id}-{rel.relationship_type}",
                    source=source_node,
                    target=target_node,
                    relationship_type=rel.relationship_type,
                    target_label=rel.target_label,
                )
            )

    return GraphResponse(
        repository_id=repository_id,
        nodes=nodes,
        edges=edges,
        total_files=len(files),
        total_functions=sum(func_counts.values()),
        total_classes=sum(class_counts.values()),
        total_relationships=len(relationships),
    )


# ---------------------------------------------------------------------------
# Security findings
# ---------------------------------------------------------------------------

def get_security_findings(db: Session, repository_id: int) -> SecuritySummary:
    """Return all security findings for a repository, grouped by severity."""
    findings = (
        db.query(SecurityFinding)
        .filter(SecurityFinding.repository_id == repository_id)
        # High severity first.
        .order_by(
            func.case(
                (SecurityFinding.severity == "high", 1),
                (SecurityFinding.severity == "medium", 2),
                else_=3,
            )
        )
        .all()
    )

    counts = Counter(f.severity for f in findings)
    return SecuritySummary(
        repository_id=repository_id,
        high_count=counts.get("high", 0),
        medium_count=counts.get("medium", 0),
        low_count=counts.get("low", 0),
        total_count=len(findings),
        findings=[SecurityFindingRead.model_validate(f) for f in findings],
    )


# ---------------------------------------------------------------------------
# Summaries
# ---------------------------------------------------------------------------

def get_repo_summary(db: Session, repository_id: int) -> RepositorySummary | None:
    """Return the latest whole-repository summary, or None if not yet generated."""
    return (
        db.query(RepositorySummary)
        .filter(
            RepositorySummary.repository_id == repository_id,
            RepositorySummary.scope == "repository",
        )
        .order_by(RepositorySummary.created_at.desc())
        .first()
    )


# ---------------------------------------------------------------------------
# Repository overview stats
# ---------------------------------------------------------------------------

def get_repo_overview(db: Session, repository_id: int) -> RepositoryOverview:
    """Aggregate stats for the repository overview / dashboard card."""
    files = get_repo_files(db, repository_id)

    func_count = (
        db.query(func.count(RepositoryFunction.id))
        .filter(RepositoryFunction.repository_id == repository_id)
        .scalar()
        or 0
    )
    class_count = (
        db.query(func.count(RepositoryClass.id))
        .filter(RepositoryClass.repository_id == repository_id)
        .scalar()
        or 0
    )
    rel_count = (
        db.query(func.count(CodeRelationship.id))
        .filter(CodeRelationship.repository_id == repository_id)
        .scalar()
        or 0
    )

    lang_breakdown: dict[str, int] = Counter(
        f.language for f in files if f.language
    )

    # Top files = files with the most outgoing relationships (most connected).
    file_rel_counts: Counter[int] = Counter(
        rel.source_id
        for rel in db.query(CodeRelationship.source_id)
        .filter(
            CodeRelationship.repository_id == repository_id,
            CodeRelationship.source_type == "file",
        )
        .all()
    )
    top_file_ids = [fid for fid, _ in file_rel_counts.most_common(5)]
    file_map = {f.id: f for f in files}
    top_files = [
        FileRead.model_validate(file_map[fid])
        for fid in top_file_ids
        if fid in file_map
    ]

    summary_row = get_repo_summary(db, repository_id)

    return RepositoryOverview(
        repository_id=repository_id,
        file_count=len(files),
        function_count=func_count,
        class_count=class_count,
        relationship_count=rel_count,
        language_breakdown=lang_breakdown,
        top_files=top_files,
        summary=summary_row.summary if summary_row else None,
    )


# ---------------------------------------------------------------------------
# Knowledge search (used by AI agent for context retrieval)
# ---------------------------------------------------------------------------

def search_knowledge(
    db: Session, repository_id: int, query: str, limit: int = 10
) -> list[RepositoryFile]:
    """Simple keyword search across file paths, module names and summaries.

    Returns up to `limit` RepositoryFile rows most likely to contain
    relevant context for the AI agent. Falls back to returning the
    top files by relationship count if nothing matches.
    """
    q = query.strip().lower()

    # 1. Exact / partial path match.
    results = (
        db.query(RepositoryFile)
        .filter(
            RepositoryFile.repository_id == repository_id,
            RepositoryFile.path.ilike(f"%{q}%"),
        )
        .limit(limit)
        .all()
    )

    if len(results) < limit:
        # 2. Module name match.
        more = (
            db.query(RepositoryFile)
            .filter(
                RepositoryFile.repository_id == repository_id,
                RepositoryFile.module.ilike(f"%{q}%"),
                RepositoryFile.id.notin_([r.id for r in results]),
            )
            .limit(limit - len(results))
            .all()
        )
        results += more

    if len(results) < limit:
        # 3. Function name match across functions in this repo.
        func_file_ids = [
            row.file_id
            for row in db.query(RepositoryFunction.file_id)
            .filter(
                RepositoryFunction.repository_id == repository_id,
                RepositoryFunction.name.ilike(f"%{q}%"),
            )
            .distinct()
            .limit(limit)
            .all()
        ]
        existing_ids = {r.id for r in results}
        more_files = [
            db.get(RepositoryFile, fid)
            for fid in func_file_ids
            if fid not in existing_ids
        ]
        results += [f for f in more_files if f is not None][: limit - len(results)]

    if not results:
        # 4. Fallback — most connected files.
        results = (
            db.query(RepositoryFile)
            .filter(RepositoryFile.repository_id == repository_id)
            .order_by(RepositoryFile.path)
            .limit(limit)
            .all()
        )

    return results


# ---------------------------------------------------------------------------
# Write helpers (used by runner.py)
# ---------------------------------------------------------------------------

def upsert_file(
    db: Session,
    repository_id: int,
    path: str,
    filename: str,
    extension: str | None,
    language: str | None,
    module: str | None,
    size: int,
) -> RepositoryFile:
    """Insert or update a RepositoryFile row (idempotent on re-run).

    Uses the unique constraint (repository_id, path) to decide whether
    to insert or update.
    """
    existing = (
        db.query(RepositoryFile)
        .filter_by(repository_id=repository_id, path=path)
        .first()
    )
    if existing:
        existing.filename = filename
        existing.extension = extension
        existing.language = language
        existing.module = module
        existing.size = size
        db.flush()
        return existing

    file_row = RepositoryFile(
        repository_id=repository_id,
        path=path,
        filename=filename,
        extension=extension,
        language=language,
        module=module,
        size=size,
        created_at=datetime.utcnow(),
    )
    db.add(file_row)
    db.flush()
    return file_row


def delete_analysis_data(db: Session, repository_id: int) -> None:
    """Wipe all analysis data for a repository before a fresh re-run.

    Cascade deletes on the FK handle functions, classes, summaries, etc.
    We only need to delete the top-level rows.
    """
    db.query(CodeRelationship).filter_by(repository_id=repository_id).delete()
    db.query(SecurityFinding).filter_by(repository_id=repository_id).delete()
    db.query(RepositorySummary).filter_by(repository_id=repository_id).delete()
    # Deleting RepositoryFile cascades to functions, classes, and file_summaries.
    db.query(RepositoryFile).filter_by(repository_id=repository_id).delete()
    db.flush()


# ---------------------------------------------------------------------------
# Analysis job helpers
# ---------------------------------------------------------------------------

def get_latest_job(db: Session, repository_id: int) -> AnalysisJob | None:
    """Return the most recent analysis job for a repository."""
    return (
        db.query(AnalysisJob)
        .filter(AnalysisJob.repository_id == repository_id)
        .order_by(AnalysisJob.created_at.desc())
        .first()
    )


def update_repo_analysis_status(
    db: Session, repository_id: int, status: str
) -> None:
    """Update the analysis_status shortcut field on the Repository row."""
    repo = db.get(Repository, repository_id)
    if repo:
        repo.analysis_status = status
        if status == "completed":
            repo.last_analyzed_at = datetime.utcnow()
        db.flush()
