"""Backend API smoke tests (SQLite mode)."""
import os
import tempfile

import pytest

_fd, _path = tempfile.mkstemp(suffix=".db")
os.close(_fd)
os.environ["USE_SQLITE"] = "1"
os.environ["SQLITE_PATH"] = _path
os.environ["SUPABASE_URL"] = ""
os.environ["SUPABASE_SERVICE_ROLE_KEY"] = ""
os.environ["SECRET_KEY"] = "test-secret"


from app import create_app  # noqa: E402


@pytest.fixture()
def client():
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    data = r.get_json()
    assert data["status"] == "ok"
    assert data["auth_mode"] == "sqlite"


def _register_and_login(client, email):
    r = client.post(
        "/api/auth/register",
        json={"full_name": "Test User", "email": email, "password": "password123"},
    )
    assert r.status_code in (201, 409)
    r = client.post(
        "/api/auth/login",
        json={"email": email, "password": "password123"},
    )
    assert r.status_code == 200
    data = r.get_json()
    assert "token" in data
    return data["token"]


def test_register_login_flow(client):
    token = _register_and_login(client, "login_flow@example.com")
    assert token


def _auth_header(token):
    return {"Authorization": f"Bearer {token}"}


def test_social_data_and_dashboard(client):
    token = _register_and_login(client, "social@example.com")
    h = _auth_header(token)

    payload = {
        "platform": "Instagram",
        "post_name": "Test Post",
        "campaign_name": "Camp A",
        "date": "2025-08-01",
        "content_type": "Reel",
        "engagement_type": "Organic",
        "reach": 1000,
        "impressions": 1500,
        "likes": 50,
        "comments": 5,
        "shares": 10,
        "clicks": 20,
        "conversions": 2,
        "ad_spend": 0,
    }
    r = client.post("/api/social-data", json=payload, headers=h)
    assert r.status_code == 201

    r = client.get("/api/dashboard/summary", headers=h)
    assert r.status_code == 200
    summary = r.get_json()["summary"]
    assert summary["total_reach"] == 1000
    assert summary["total_engagement"] == 65
    assert summary["is_demo"] is False

    r = client.get("/api/analytics", headers=h)
    assert r.status_code == 200
    assert "overview" in r.get_json()

    r = client.post(
        "/api/social-data/import-csv",
        json={
            "records": [
                {
                    "platform": "Facebook",
                    "post_name": "CSV Post",
                    "campaign_name": "Camp B",
                    "date": "2025-09-01",
                    "content_type": "Image",
                    "engagement_type": "Paid",
                    "reach": 500,
                    "impressions": 800,
                    "likes": 10,
                    "comments": 1,
                    "shares": 2,
                    "clicks": 30,
                    "conversions": 3,
                    "ad_spend": 100,
                }
            ]
        },
        headers=h,
    )
    assert r.status_code == 200
    assert r.get_json()["imported"] == 1

    r = client.get("/api/profile", headers=h)
    assert r.status_code == 200

    r = client.put(
        "/api/profile",
        json={"full_name": "Updated Name", "email": "social@example.com"},
        headers=h,
    )
    assert r.status_code == 200
    assert r.get_json()["user"]["full_name"] == "Updated Name"

    r = client.post("/api/auth/logout", headers=h)
    assert r.status_code == 200


def test_unauthorized(client):
    r = client.get("/api/dashboard/summary")
    assert r.status_code == 401
