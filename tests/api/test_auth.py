"""Accounts: sign-up, sign-in, refresh, sign-out."""

from fastapi.testclient import TestClient

from app.services import auth

ACCOUNT = {"email": "Test.User@example.test", "password": "local-test-only-1"}


def register(client: TestClient):  # type: ignore[no-untyped-def]
    return client.post("/api/v1/auth/register", json=ACCOUNT)


def test_register_signs_in_with_a_protected_cookie(client: TestClient) -> None:
    reply = register(client)
    assert reply.status_code == 201
    assert reply.json()["email"] == "test.user@example.test"
    cookie = reply.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie
    assert client.post("/api/v1/auth/refresh").status_code == 200


def test_login_and_wrong_password(client: TestClient) -> None:
    register(client)
    assert client.post("/api/v1/auth/login", json=ACCOUNT).status_code == 200
    for bad in (
        {**ACCOUNT, "password": "wrong-password"},
        {**ACCOUNT, "email": "nobody@example.test"},
    ):
        reply = client.post("/api/v1/auth/login", json=bad)
        assert reply.status_code == 401
        assert reply.json()["error"]["message"] == "The email or password is not correct."


def test_duplicate_email_and_weak_input(client: TestClient) -> None:
    register(client)
    assert register(client).status_code == 400
    short = {"email": "a@example.test", "password": "short"}
    assert client.post("/api/v1/auth/register", json=short).status_code == 400
    assert "short" not in client.post("/api/v1/auth/register", json=short).text


def test_logout_ends_the_session(client: TestClient) -> None:
    register(client)
    assert client.post("/api/v1/auth/logout").status_code == 204
    assert client.post("/api/v1/auth/refresh").status_code == 401


def test_tokens_cannot_be_forged_swapped_or_reused_late() -> None:
    token = auth.make_token("us_1", "access", 60)
    assert auth.read_token(token, "access") == "us_1"
    assert auth.read_token(token, "refresh") is None
    assert auth.read_token(token[:-2] + "xx", "access") is None
    assert auth.read_token(auth.make_token("us_1", "access", -1), "access") is None
    assert auth.read_token("é.é.é", "access") is None
