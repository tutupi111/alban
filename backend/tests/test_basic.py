import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.db import init_db
from app.seed import seed_database

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_db(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    monkeypatch.setenv("DATABASE_PATH", str(db_path))
    monkeypatch.setenv("MEDIA_DIR", str(tmp_path / "media"))
    monkeypatch.setenv("THUMBNAIL_DIR", str(tmp_path / "thumbnails"))
    monkeypatch.setenv("EXPORT_DIR", str(tmp_path / "exports"))
    monkeypatch.setenv("BACKUP_DIR", str(tmp_path / "backups"))
    init_db()
    seed_database()
    yield


def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["service"] == "family-album"


def test_login():
    resp = client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data
    assert data["user"]["username"] == "admin"


def test_login_fail():
    resp = client.post("/api/auth/login", json={"username": "admin", "password": "wrong"})
    assert resp.status_code == 401


def test_children():
    login = client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
    token = login.json()["access_token"]
    resp = client.get("/api/children", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    children = resp.json()
    items = children.get("items", children) if isinstance(children, dict) else children
    assert len(items) >= 2
    names = [c["name"] for c in items]
    assert "陈铭" in names
    assert "陈希" in names


def test_unauthenticated_assets():
    resp = client.get("/api/assets")
    assert resp.status_code == 401
