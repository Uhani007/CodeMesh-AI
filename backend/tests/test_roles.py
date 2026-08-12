from app.core.roles import (
    ASSIGNABLE_ROLES,
    Permission,
    Role,
    has_permission,
    normalize_role,
)


def test_owner_has_all_permissions():
    for perm in Permission:
        assert has_permission(Role.OWNER, perm)


def test_admin_can_manage_but_not_delete_org():
    assert has_permission(Role.ADMIN, Permission.MANAGE_MEMBERS)
    assert has_permission(Role.ADMIN, Permission.MANAGE_REPOS)
    assert not has_permission(Role.ADMIN, Permission.DELETE_ORG)


def test_developer_can_analyze_not_manage():
    assert has_permission(Role.DEVELOPER, Permission.ANALYZE_REPOS)
    assert not has_permission(Role.DEVELOPER, Permission.MANAGE_REPOS)
    assert not has_permission(Role.DEVELOPER, Permission.MANAGE_MEMBERS)


def test_viewer_is_read_only():
    assert has_permission(Role.VIEWER, Permission.VIEW_REPOS)
    assert not has_permission(Role.VIEWER, Permission.ANALYZE_REPOS)
    assert not has_permission(Role.VIEWER, Permission.UPDATE_ORG)


def test_normalize_role_case_insensitive():
    assert normalize_role("owner") == Role.OWNER
    assert normalize_role("Developer") == Role.DEVELOPER


def test_owner_not_assignable_via_api():
    assert Role.OWNER not in ASSIGNABLE_ROLES
    assert set(ASSIGNABLE_ROLES) == {Role.ADMIN, Role.DEVELOPER, Role.VIEWER}


def test_has_permission_bad_role_is_false():
    assert not has_permission("SUPERUSER", Permission.VIEW_ORG)
