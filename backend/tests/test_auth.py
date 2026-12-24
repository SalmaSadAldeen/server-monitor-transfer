import pytest


@pytest.mark.parametrize("path", ["/api/files", "/api/monitoring", "/api/auth/me"])
def test_protected_without_login(client, path):
    assert client.get(path).status_code == 401


def test_login_then_logout(logged_in):
    assert logged_in.get("/api/auth/me").json() == {"username": "admin"}
    logged_in.post("/api/auth/logout")
    assert logged_in.get("/api/auth/me").status_code == 401


def test_too_many_wrong_passwords(client):
    codes = [
        client.post("/api/auth/login", json={"password": "wrong"}).status_code
        for _ in range(6)
    ]
    assert codes == [401] * 5 + [429]
