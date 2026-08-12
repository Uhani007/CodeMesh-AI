"""Organization roles and a lightweight permission model.

Roles (highest to lowest privilege):
    OWNER     - full access, exactly one per organization (the creator)
    ADMIN     - manage members and repositories
    DEVELOPER - view / analyze repositories
    VIEWER    - read-only access

Permission checks are intentionally simple: each permission maps to the
set of roles allowed to perform it. This avoids a complicated ACL system
while still giving us real, testable enforcement.
"""
from enum import Enum


class Role(str, Enum):
    OWNER = "OWNER"
    ADMIN = "ADMIN"
    DEVELOPER = "DEVELOPER"
    VIEWER = "VIEWER"


class Permission(str, Enum):
    # organization
    VIEW_ORG = "view_org"
    UPDATE_ORG = "update_org"
    DELETE_ORG = "delete_org"
    # members
    VIEW_MEMBERS = "view_members"
    MANAGE_MEMBERS = "manage_members"
    # repositories
    VIEW_REPOS = "view_repos"
    ANALYZE_REPOS = "analyze_repos"
    MANAGE_REPOS = "manage_repos"


# Role -> permissions granted. OWNER implicitly has everything.
_ROLE_PERMISSIONS: dict[Role, set[Permission]] = {
    Role.OWNER: set(Permission),
    Role.ADMIN: {
        Permission.VIEW_ORG,
        Permission.UPDATE_ORG,
        Permission.VIEW_MEMBERS,
        Permission.MANAGE_MEMBERS,
        Permission.VIEW_REPOS,
        Permission.ANALYZE_REPOS,
        Permission.MANAGE_REPOS,
    },
    Role.DEVELOPER: {
        Permission.VIEW_ORG,
        Permission.VIEW_MEMBERS,
        Permission.VIEW_REPOS,
        Permission.ANALYZE_REPOS,
    },
    Role.VIEWER: {
        Permission.VIEW_ORG,
        Permission.VIEW_MEMBERS,
        Permission.VIEW_REPOS,
    },
}

# Roles that can be assigned via the API (OWNER is set only at creation
# and transferred explicitly, not assigned like other roles).
ASSIGNABLE_ROLES = [Role.ADMIN, Role.DEVELOPER, Role.VIEWER]


def normalize_role(value: str) -> Role:
    """Parse a role string into a Role, raising ValueError if invalid."""
    return Role(str(value).upper())


def has_permission(role: Role | str, permission: Permission) -> bool:
    try:
        role = role if isinstance(role, Role) else normalize_role(role)
    except ValueError:
        return False
    return permission in _ROLE_PERMISSIONS.get(role, set())
