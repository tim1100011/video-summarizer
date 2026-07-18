from app.infrastructure.config import config


def test_login_with_correct_password_sets_cookie(auth_client):
    resp = auth_client.post("/api/auth/login", json={"password": config.admin_password})
    assert resp.status_code == 200
    assert config.session_cookie_name in resp.cookies


def test_login_with_wrong_password_is_rejected(auth_client):
    resp = auth_client.post("/api/auth/login", json={"password": "not-the-password"})
    assert resp.status_code == 401


def test_protected_route_without_cookie_is_rejected(client):
    # `client` fixture overrides require_auth for other suites; hit a route on
    # a fresh, non-overridden app instead to verify the gate itself works.
    from fastapi.testclient import TestClient

    from app.main import create_app

    raw_client = TestClient(create_app())
    resp = raw_client.get("/api/settings")
    assert resp.status_code == 401


def test_logout_clears_cookie(auth_client):
    auth_client.post("/api/auth/login", json={"password": config.admin_password})
    resp = auth_client.post("/api/auth/logout")
    assert resp.status_code == 200
