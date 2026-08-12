from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.roles import Permission, Role
from app.models import Organization, OrganizationMember, User
from app.schemas.organization import (
    MemberInvite,
    MemberRead,
    MemberRoleUpdate,
    OrganizationCreate,
    OrganizationRead,
    OrganizationUpdate,
)
from app.services.auth import get_current_user
from app.services.membership import get_membership, is_owner, require_permission

router = APIRouter(prefix="/organizations", tags=["organizations"])


@router.post("", response_model=OrganizationRead, status_code=status.HTTP_201_CREATED)
def create_organization(
    payload: OrganizationCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    org = Organization(name=payload.name, owner_id=user.id)
    db.add(org)
    db.flush()
    # The creator is always the OWNER.
    db.add(OrganizationMember(organization_id=org.id, user_id=user.id, role=Role.OWNER.value))
    db.commit()
    db.refresh(org)
    return org


@router.get("", response_model=list[OrganizationRead])
def list_organizations(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    # Multi-tenant: only organizations the user is a member of.
    return (
        db.query(Organization)
        .join(OrganizationMember)
        .filter(OrganizationMember.user_id == user.id)
        .all()
    )


@router.get("/{organization_id}", response_model=OrganizationRead)
def get_organization(
    organization_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    require_permission(db, organization_id, user.id, Permission.VIEW_ORG)
    return db.get(Organization, organization_id)


@router.patch("/{organization_id}", response_model=OrganizationRead)
def update_organization(
    organization_id: int,
    payload: OrganizationUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    require_permission(db, organization_id, user.id, Permission.UPDATE_ORG)
    org = db.get(Organization, organization_id)
    org.name = payload.name
    db.commit()
    db.refresh(org)
    return org


@router.get("/{organization_id}/members", response_model=list[MemberRead])
def list_members(
    organization_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    require_permission(db, organization_id, user.id, Permission.VIEW_MEMBERS)
    return db.query(OrganizationMember).filter_by(organization_id=organization_id).all()


@router.post(
    "/{organization_id}/members",
    response_model=MemberRead,
    status_code=status.HTTP_201_CREATED,
)
def add_member(
    organization_id: int,
    payload: MemberInvite,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    require_permission(db, organization_id, user.id, Permission.MANAGE_MEMBERS)
    invited = db.query(User).filter(User.email == payload.email).first()
    if not invited:
        raise HTTPException(status_code=404, detail="No user with that email")
    existing = (
        db.query(OrganizationMember)
        .filter_by(organization_id=organization_id, user_id=invited.id)
        .first()
    )
    if existing:
        raise HTTPException(status_code=409, detail="User is already a member")
    member = OrganizationMember(
        organization_id=organization_id, user_id=invited.id, role=payload.role
    )
    db.add(member)
    db.commit()
    db.refresh(member)
    return member


@router.patch("/{organization_id}/members/{member_id}", response_model=MemberRead)
def update_member_role(
    organization_id: int,
    member_id: int,
    payload: MemberRoleUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    require_permission(db, organization_id, user.id, Permission.MANAGE_MEMBERS)
    member = _get_org_member(db, organization_id, member_id)
    if is_owner(member):
        raise HTTPException(status_code=400, detail="Cannot change the owner's role")
    member.role = payload.role
    db.commit()
    db.refresh(member)
    return member


@router.delete("/{organization_id}/members/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_member(
    organization_id: int,
    member_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    require_permission(db, organization_id, user.id, Permission.MANAGE_MEMBERS)
    member = _get_org_member(db, organization_id, member_id)
    if is_owner(member):
        raise HTTPException(status_code=400, detail="Cannot remove the organization owner")
    db.delete(member)
    db.commit()


def _get_org_member(db: Session, organization_id: int, member_id: int) -> OrganizationMember:
    member = (
        db.query(OrganizationMember)
        .filter_by(id=member_id, organization_id=organization_id)
        .first()
    )
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    return member
