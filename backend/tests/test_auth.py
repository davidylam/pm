from app.auth import hash_password, verify_password


def test_login_sets_http_only_session_cookie(client):
    response = client.post("/api/login", json={"username": "user", "password": "password"})
    assert response.status_code == 200
    assert response.json() == {"username": "user"}
    assert "pm_session" in response.headers["set-cookie"]
    assert "httponly" in response.headers["set-cookie"].lower()


def test_wrong_password_is_rejected(client):
    response = client.post("/api/login", json={"username": "user", "password": "wrong"})
    assert response.status_code == 401
    assert client.get("/api/board").status_code == 401


def test_unknown_user_is_rejected(client):
    response = client.post("/api/login", json={"username": "nobody", "password": "password"})
    assert response.status_code == 401


def test_board_requires_sign_in(client):
    assert client.get("/api/board").status_code == 401


def test_logout_ends_session(signed_in):
    assert signed_in.get("/api/board").status_code == 200
    assert signed_in.post("/api/logout").status_code == 204
    assert signed_in.get("/api/board").status_code == 401


def test_password_hash_round_trip():
    stored = hash_password("secret")
    assert stored.startswith("pbkdf2_sha256$")
    assert verify_password("secret", stored)
    assert not verify_password("other", stored)
