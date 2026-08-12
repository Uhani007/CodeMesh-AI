"""Integration tests for multi-tenant isolation and role enforcement."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app

engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def _override_db():
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(autouse=True)
def _setup():
    Base.metadata.create_all(bind=engine)
    app.dependency_overrides[get_db] = _override_db
    yield
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


client = TestClient(app)


def _signup_login(email: str) -> str:
    client.post("/api/auth/signup", json={"email": email, "password": "pw123456"})
    r = client.post("/api/auth/login", data={"username": email, "password": "pw123456"})
    return r.json()["access_token"]


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_creator_is_owner_and_can_be_seen():
    token = _signup_login("owner@a.com")
    org = client.post("/api/organizations", json={"name": "A"}, headers=_auth(token)).json()
    assert org["owner_id"]
    members = client.get(f"/api/organizations/{org['id']}/members", headers=_auth(token)).json()
    assert members[0]["role"] == "OWNER"


def test_non_member_cannot_access_org():
    owner = _signup_login("owner2@a.com")
    outsider = _signup_login("outsider@b.com")
    org = client.post("/api/organizations", json={"name": "A"}, headers=_auth(owner)).json()

    # Outsider gets 404 (not even existence leaked)
    r = client.get(f"/api/organizations/{org['id']}", headers=_auth(outsider))
    assert r.status_code == 404
    r = client.get(f"/api/organizations/{org['id']}/members", headers=_auth(outsider))
    assert r.status_code == 404


def test_viewer_cannot_update_org_or_add_members():
    owner = _signup_login("owner3@a.com")
    viewer_email = "viewer@a.com"
    _signup_login(viewer_email)
    org = client.post("/api/organizations", json={"name": "A"}, headers=_auth(owner)).json()

    # Owner adds viewer
    r = client.post(
        f"/api/organizations/{org['id']}/members",
        json={"email": viewer_email, "role": "VIEWER"},
        headers=_auth(owner),
    )
    assert r.status_code == 201

    viewer_token = client.post(
        "/api/auth/login", data={"username": viewer_email, "password": "pw123456"}
    ).json()["access_token"]

    # Viewer can view
    assert client.get(f"/api/organizations/{org['id']}", headers=_auth(viewer_token)).status_code == 200
    # Viewer cannot update
    r = client.patch(
        f"/api/organizations/{org['id']}", json={"name": "B"}, headers=_auth(viewer_token)
    )
    assert r.status_code == 403
    # Viewer cannot add members
    r = client.post(
        f"/api/organizations/{org['id']}/members",
        json={"email": "x@a.com", "role": "VIEWER"},
        headers=_auth(viewer_token),
    )
    assert r.status_code == 403


def test_admin_can_manage_members_owner_role_protected():
    owner = _signup_login("owner4@a.com")
    admin_email = "admin@a.com"
    _signup_login(admin_email)
    org = client.post("/api/organizations", json={"name": "A"}, headers=_auth(owner)).json()

    client.post(
        f"/api/organizations/{org['id']}/members",
        json={"email": admin_email, "role": "ADMIN"},
        headers=_auth(owner),
    )
    admin_token = client.post(
        "/api/auth/login", data={"username": admin_email, "password": "pw123456"}
    ).json()["access_token"]

    members = client.get(
        f"/api/organizations/{org['id']}/members", headers=_auth(admin_token)
    ).json()
    owner_member = next(m for m in members if m["role"] == "OWNER")

    # Admin cannot change owner's role
    r = client.patch(
        f"/api/organizations/{org['id']}/members/{owner_member['id']}",
        json={"role": "VIEWER"},
        headers=_auth(admin_token),
    )
    assert r.status_code == 400


def test_repository_scoped_to_org_members():
    owner = _signup_login("owner5@a.com")
    outsider = _signup_login("outsider2@b.com")
    org = client.post("/api/organizations", json={"name": "A"}, headers=_auth(owner)).json()
    repo = client.post(
        "/api/repositories",
        json={"name": "r", "organization_id": org["id"]},
        headers=_auth(owner),
    ).json()

    # Outsider cannot view the repo
    r = client.get(f"/api/repositories/{repo['id']}", headers=_auth(outsider))
    assert r.status_code == 404
    # Outsider's repo list is empty
    assert client.get("/api/repositories", headers=_auth(outsider)).json() == []
