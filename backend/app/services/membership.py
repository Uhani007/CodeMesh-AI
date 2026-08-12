"""Central place for multi-tenant / permission enforcement.

Every organization-scoped API route should go through one of these helpers
so that a user can only ever touch data belonging to organizations they are
a member of, and only perform actions their role permits.
"""
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.roles import Permission, Role, has_permission
from app.models import OrganizationMember


def get_membership(db: Session, organization_id: int, user_id: int) -> OrganizationMember:
    """Return the membership record or 404.

    We return 404 (not 403) when the user is not a member so that the
    existence of another tenant's organization is not leaked.
    """
    member = (
        db.query(OrganizationMember)
        .filter_by(organization_id=organization_id, user_id=user_id)
        .first()
    )
    if not member:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found")
    return member


def require_permission(
    db: Session, organization_id: int, user_id: int, permission: Permission
) -> OrganizationMember:
    """Ensure the user is a member AND has the given permission."""
    member = get_membership(db, organization_id, user_id)
    if not has_permission(member.role, permission):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to perform this action",
        )
    return member


def is_owner(member: OrganizationMember) -> bool:
    return str(member.role).upper() == Role.OWNER.value
