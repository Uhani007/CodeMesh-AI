"""Repository API routes.

Endpoints
─────────
POST   /repositories                          Create a repository record
GET    /repositories                          List repos the user can access
GET    /repositories/{id}                     Get a single repo
DELETE /repositories/{id}                     Delete a repo (OWNER/ADMIN)

POST   /repositories/{id}/analysis-jobs       Trigger analysis
GET    /repositories/{id}/analysis-jobs/latest  Latest job status

GET    /repositories/{id}/files               Indexed files
GET    /repositories/{id}/functions           Indexed functions
GET    /repositories/{id}/graph               Dependency graph (nodes + edges)
GET    /repositories/{id}/security            Security findings
GET    /repositories/{id}/overview            Stats overview card
"""
from datetime import datetime

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.roles import Permission
from app.models import AnalysisJob, OrganizationMember, Repository, User
from app.schemas.code_index import (
    FileRead,
    FunctionRead,
    GraphResponse,
    RepositoryOverview,
    SecuritySummary,
)
from app.schemas.repository import AnalysisJobRead, RepositoryCreate, RepositoryRead
from app.services.auth import get_current_user
from app.services.membership import require_permission
from app.services import repository as repo_svc

router = APIRouter(prefix="/repositories", tags=["repositories"])


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _get_scoped_repository(
    db: Session, repository_id: int, user_id: int, permission: Permission
) -> Repository:
    repo = db.get(Repository, repository_id)
    if not repo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Repository not found")
    require_permission(db, repo.organization_id, user_id, permission)
    return repo


# ---------------------------------------------------------------------------
# CRUD
# ---------------------------------------------------------------------------

@router.post("", response_model=RepositoryRead, status_code=status.HTTP_201_CREATED)
def create_repository(
    payload: RepositoryCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Create a new repository record within a workspace.

    The caller must have MANAGE_REPOS permission in the organization.
    The `url` field should be a public GitHub repository URL, e.g.
    `https://github.com/owner/repo`. Analysis is triggered separately.
    """
    require_permission(db, payload.organization_id, user.id, Permission.MANAGE_REPOS)
    repo = Repository(
        **payload.model_dump(exclude={"default_branch"}),
        owner_id=user.id,
        default_branch=payload.default_branch or "main",
        analysis_status="idle",
    )
    db.add(repo)
    db.commit()
    db.refresh(repo)
    return repo


@router.get("", response_model=list[RepositoryRead])
def list_repositories(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """List all repositories the current user can access (multi-tenant scoped)."""
    return (
        db.query(Repository)
        .join(
            OrganizationMember,
            Repository.organization_id == OrganizationMember.organization_id,
        )
        .filter(OrganizationMember.user_id == user.id)
        .all()
    )


@router.get("/{repository_id}", response_model=RepositoryRead)
def get_repository(
    repository_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Get a single repository by ID."""
    return _get_scoped_repository(db, repository_id, user.id, Permission.VIEW_REPOS)


@router.delete("/{repository_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_repository(
    repository_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Delete a repository and all its analysis data (CASCADE)."""
    repo = _get_scoped_repository(db, repository_id, user.id, Permission.MANAGE_REPOS)
    db.delete(repo)
    db.commit()


# ---------------------------------------------------------------------------
# Analysis jobs
# ---------------------------------------------------------------------------

def _run_analysis_stub(job_id: int, repository_id: int, db_url: str) -> None:
    """Placeholder background task — will be replaced by the real runner.

    Creates its own DB session because FastAPI closes the request session
    before the background task runs.
    """
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from app.models import AnalysisJob, Repository

    engine = create_engine(db_url)
    Session = sessionmaker(bind=engine)
    db = Session()
    try:
        job = db.get(AnalysisJob, job_id)
        repo = db.get(Repository, repository_id)
        if not job or not repo:
            return

        # Mark as running.
        job.status = "running"
        job.started_at = datetime.utcnow()
        repo.analysis_status = "running"
        db.commit()

        # TODO: replace this block with `run_analysis(job_id, repository_id, db)`
        # from app.services.analysis import run_analysis
        # run_analysis(job_id, repository_id, db)

        # Temporary: mark completed immediately (nothing analyzed yet).
        job.status = "completed"
        job.completed_at = datetime.utcnow()
        job.message = "Runner not yet implemented — stub completed."
        repo.analysis_status = "completed"
        repo.last_analyzed_at = datetime.utcnow()
        db.commit()
    except Exception as exc:
        import traceback
        db.rollback()
        job = db.get(AnalysisJob, job_id)
        repo = db.get(Repository, repository_id)
        if job:
            job.status = "failed"
            job.completed_at = datetime.utcnow()
            job.error_traceback = traceback.format_exc()
        if repo:
            repo.analysis_status = "failed"
        db.commit()
    finally:
        db.close()


@router.post("/{repository_id}/analysis-jobs", response_model=AnalysisJobRead, status_code=status.HTTP_202_ACCEPTED)
def create_analysis_job(
    repository_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Trigger a new analysis job for a repository.

    Returns HTTP 202 immediately. Poll `GET /analysis-jobs/latest` for status.
    Requires ANALYZE_REPOS permission.
    """
    repo = _get_scoped_repository(db, repository_id, user.id, Permission.ANALYZE_REPOS)

    # Block concurrent analyses.
    if repo.analysis_status == "running":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An analysis is already running for this repository.",
        )

    job = AnalysisJob(
        repository_id=repo.id,
        status="pending",
        message="Analysis queued.",
    )
    db.add(job)
    repo.analysis_status = "pending"
    db.commit()
    db.refresh(job)

    # Kick off analysis in background (replace stub with real runner later).
    from app.core.config import get_settings
    background_tasks.add_task(
        _run_analysis_stub,
        job_id=job.id,
        repository_id=repo.id,
        db_url=get_settings().database_url,
    )

    return job


@router.get("/{repository_id}/analysis-jobs/latest", response_model=AnalysisJobRead)
def get_latest_analysis_job(
    repository_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Return the most recent analysis job for a repository (for status polling)."""
    _get_scoped_repository(db, repository_id, user.id, Permission.VIEW_REPOS)
    job = repo_svc.get_latest_job(db, repository_id)
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No analysis jobs found for this repository.")
    return job


# ---------------------------------------------------------------------------
# Analysis result endpoints
# ---------------------------------------------------------------------------

@router.get("/{repository_id}/files", response_model=list[FileRead])
def list_files(
    repository_id: int,
    language: str | None = Query(default=None, description="Filter by language, e.g. 'Python'"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """List all indexed source files for a repository.

    Optionally filter by `language` query param.
    """
    _get_scoped_repository(db, repository_id, user.id, Permission.VIEW_REPOS)
    files = repo_svc.get_repo_files(db, repository_id)
    if language:
        files = [f for f in files if (f.language or "").lower() == language.lower()]
    return files


@router.get("/{repository_id}/functions", response_model=list[FunctionRead])
def list_functions(
    repository_id: int,
    file_id: int | None = Query(default=None, description="Filter by file ID"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """List all indexed functions for a repository, optionally filtered by file."""
    _get_scoped_repository(db, repository_id, user.id, Permission.VIEW_REPOS)
    return repo_svc.get_repo_functions(db, repository_id, file_id=file_id)


@router.get("/{repository_id}/graph", response_model=GraphResponse)
def get_graph(
    repository_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Return the full dependency graph as nodes and edges.

    Nodes = indexed files. Edges = import/call/inherit relationships.
    Unresolved external imports appear as synthetic external nodes.
    Consume this with React Flow or Mermaid on the frontend.
    """
    _get_scoped_repository(db, repository_id, user.id, Permission.VIEW_REPOS)
    return repo_svc.get_repo_graph(db, repository_id)


@router.get("/{repository_id}/security", response_model=SecuritySummary)
def get_security(
    repository_id: int,
    severity: str | None = Query(
        default=None,
        description="Filter by severity: 'high', 'medium', 'low'",
    ),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Return security findings for a repository, ordered high → medium → low.

    Pass `?severity=high` to filter. This is detection/awareness only,
    not a full vulnerability scanner.
    """
    _get_scoped_repository(db, repository_id, user.id, Permission.VIEW_REPOS)
    summary = repo_svc.get_security_findings(db, repository_id)
    if severity:
        summary.findings = [f for f in summary.findings if f.severity == severity.lower()]
    return summary


@router.get("/{repository_id}/overview", response_model=RepositoryOverview)
def get_overview(
    repository_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Return the repository overview stats card.

    Includes: file/function/class/relationship counts, language breakdown,
    top recommended starting files, and the AI-generated summary.
    """
    _get_scoped_repository(db, repository_id, user.id, Permission.VIEW_REPOS)
    return repo_svc.get_repo_overview(db, repository_id)

