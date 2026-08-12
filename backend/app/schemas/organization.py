from pydantic import BaseModel, EmailStr, Field, field_validator

from app.core.roles import ASSIGNABLE_ROLES, Role, normalize_role


class OrganizationCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)


class OrganizationUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=255)


class OrganizationRead(BaseModel):
    id: int
    name: str
    owner_id: int

    model_config = {"from_attributes": True}


class MemberRead(BaseModel):
    id: int
    user_id: int
    role: str

    model_config = {"from_attributes": True}


class MemberInvite(BaseModel):
    """Add an existing user (by email) to the organization with a role."""
    email: EmailStr
    role: str = Role.VIEWER.value

    @field_validator("role")
    @classmethod
    def _valid_assignable_role(cls, v: str) -> str:
        role = normalize_role(v)
        if role not in ASSIGNABLE_ROLES:
            raise ValueError(f"role must be one of {[r.value for r in ASSIGNABLE_ROLES]}")
        return role.value


class MemberRoleUpdate(BaseModel):
    role: str

    @field_validator("role")
    @classmethod
    def _valid_assignable_role(cls, v: str) -> str:
        role = normalize_role(v)
        if role not in ASSIGNABLE_ROLES:
            raise ValueError(f"role must be one of {[r.value for r in ASSIGNABLE_ROLES]}")
        return role.value
