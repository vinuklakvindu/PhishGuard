import pytest

API = "/api/v1"


def csrf(client):
    return {"X-CSRF-TOKEN": client.get_cookie("csrf_refresh_token").value}


def test_register_login_refresh_logout(client, register):
    headers = register()
    assert client.get(f"{API}/auth/me", headers=headers).get_json()["role"] == "user"

    login = client.post(
        f"{API}/auth/login", json={"email": "USER@example.com", "password": "Passw0rd!"}
    )
    assert login.status_code == 200
    cookie = next(h for h in login.headers.getlist("Set-Cookie") if h.startswith("refresh_token"))
    assert "HttpOnly" in cookie

    assert client.post(f"{API}/auth/refresh").status_code == 401  # CSRF header missing
    refreshed = client.post(f"{API}/auth/refresh", headers=csrf(client))
    assert refreshed.status_code == 200
    token = {"Authorization": f"Bearer {refreshed.get_json()['access_token']}"}

    assert client.post(f"{API}/auth/logout", headers=csrf(client)).status_code == 200
    revoked = client.get(f"{API}/auth/me", headers=token)
    assert revoked.status_code == 401
    assert revoked.get_json()["error"]["code"] == "TOKEN_REVOKED"


def test_logout_without_a_session(client):
    assert client.post(f"{API}/auth/logout").status_code == 200


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"name": "A", "email": "nope", "password": "Passw0rd!"},
        {"name": "A", "email": "a@example.com", "password": "short1"},
        {"name": "A", "email": "a@example.com", "password": "onlyletters"},
        {"name": "  ", "email": "a@example.com", "password": "Passw0rd!"},
    ],
)
def test_register_validation(client, body):
    response = client.post(f"{API}/auth/register", json=body)
    assert response.status_code == 422
    error = response.get_json()["error"]
    assert error["code"] == "VALIDATION_ERROR" and error["details"]


def test_duplicate_email_and_bad_password(client, register):
    register()
    body = {"name": "B", "email": "user@example.com", "password": "Passw0rd!"}
    assert client.post(f"{API}/auth/register", json=body).status_code == 409
    wrong = {"email": "user@example.com", "password": "nope"}
    assert client.post(f"{API}/auth/login", json=wrong).status_code == 401


def test_profile_update_and_password_change(client, register):
    old = register()
    wrong = {"current_password": "bad", "new_password": "N3wpassword"}
    assert client.patch(f"{API}/auth/me", json=wrong, headers=old).status_code == 403
    ok = client.patch(
        f"{API}/auth/me",
        json={"name": "New", "current_password": "Passw0rd!", "new_password": "N3wpassword"},
        headers=old,
    )
    assert ok.get_json()["user"]["name"] == "New"
    assert client.get(f"{API}/auth/me", headers=old).status_code == 401


def test_delete_account(client, register):
    headers = register()
    client.post(f"{API}/scans", json={"url": "example.com"}, headers=headers)
    bad = client.delete(f"{API}/auth/me", json={"password": "x"}, headers=headers)
    assert bad.status_code == 403
    done = client.delete(f"{API}/auth/me", json={"password": "Passw0rd!"}, headers=headers)
    assert done.status_code == 200
    assert client.get(f"{API}/auth/me", headers=headers).status_code == 401


def test_last_admin_cannot_be_deleted(client, register):
    headers = register(role="admin")
    response = client.delete(f"{API}/auth/me", json={"password": "Passw0rd!"}, headers=headers)
    assert response.status_code == 409


def test_auth_is_required_and_tokens_are_checked(client):
    assert client.get(f"{API}/history").get_json()["error"]["code"] == "AUTH_REQUIRED"
    bad = client.get(f"{API}/history", headers={"Authorization": "Bearer junk"})
    assert bad.get_json()["error"]["code"] == "INVALID_TOKEN"
