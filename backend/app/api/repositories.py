from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.roles import Permission
from app.models import AnalysisJob, OrganizationMember, Repository, User
from app.schemas.repository import AnalysisJobRead, RepositoryCreate, RepositoryRead
from app.services.auth import get_current_user
from app.services.membership import require_permission

router = APIRouter(prefix="/repositories", tags=["repositories"])


@router.post("", response_model=RepositoryRead, status_code=status.HTTP_201_CREATED)
def create_repository(
    payload: RepositoryCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    # Only ADMIN/OWNER can manage repositories.
    require_permission(db, payload.organization_id, user.id, Permission.MANAGE_REPOS)
    repo = Repository(**payload.model_dump(), owner_id=user.id)
    db.add(repo)
    db.commit()
    db.refresh(repo)
    return repo


@router.get("", response_model=list[RepositoryRead])
def list_repositories(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    # Multi-tenant: only repositories in organizations the user belongs to.
    return (
        db.query(Repository)
        .join(
            OrganizationMember,
            Repository.organization_id == OrganizationMember.organization_id,
        )
        .filter(OrganizationMember.user_id == user.id)
        .all()
    )


def _get_scoped_repository(
    db: Session, repository_id: int, user_id: int, permission: Permission
) -> Repository:
    repo = db.get(Repository, repository_id)
    if not repo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Repository not found")
    # Enforce org membership + permission for the repo's organization.
    require_permission(db, repo.organization_id, user_id, permission)
    return repo


@router.get("/{repository_id}", response_model=RepositoryRead)
def get_repository(
    repository_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    return _get_scoped_repository(db, repository_id, user.id, Permission.VIEW_REPOS)


@router.delete("/{repository_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_repository(
    repository_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    repo = _get_scoped_repository(db, repository_id, user.id, Permission.MANAGE_REPOS)
    db.delete(repo)
    db.commit()


@router.post("/{repository_id}/analysis-jobs", response_model=AnalysisJobRead)
def create_analysis_job(
    repository_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    repo = _get_scoped_repository(db, repository_id, user.id, Permission.ANALYZE_REPOS)
    job = AnalysisJob(
        repository_id=repo.id,
        status="pending",
        message="Analysis execution is not implemented in P0",
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job
