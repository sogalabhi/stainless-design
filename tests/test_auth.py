"""Shared-password login: cookie session, redirects for pages, 401 for the API."""

import time

import pytest
from fastapi.testclient import TestClient
from httpx import Response

from stainless_csm.api import auth
from stainless_csm.api.main import create_app

PW = "correct horse"


def make_client(
    monkeypatch: pytest.MonkeyPatch, password: str | None = PW, **env: str
) -> TestClient:
    for name in ("STAINLESS_CSM_PASSWORD", "STAINLESS_CSM_SECRET", "STAINLESS_CSM_ENV", "VERCEL"):
        monkeypatch.delenv(name, raising=False)
    if password is not None:
        monkeypatch.setenv("STAINLESS_CSM_PASSWORD", password)
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    return TestClient(create_app(), follow_redirects=False)


def login(client: TestClient, next_: str = "/") -> Response:
    return client.post("/api/auth/login", data={"password": PW, "next": next_})


def test_disabled_when_unset(monkeypatch: pytest.MonkeyPatch) -> None:
    client = make_client(monkeypatch, password=None)
    assert client.get("/api/v1/grades").status_code == 200
    assert client.get("/api/auth/status").json() == {"enabled": False, "authenticated": True}


@pytest.mark.parametrize("env", [{"VERCEL": "1"}, {"STAINLESS_CSM_ENV": "production"}])
def test_production_without_password_refuses_to_start(
    monkeypatch: pytest.MonkeyPatch, env: dict[str, str]
) -> None:
    with pytest.raises(auth.AuthConfigError, match="STAINLESS_CSM_PASSWORD"):
        make_client(monkeypatch, password=None, **env)


def test_api_without_cookie_is_401_json(monkeypatch: pytest.MonkeyPatch) -> None:
    client = make_client(monkeypatch)
    for path in ("/api/v1/grades", "/docs", "/openapi.json"):
        r = client.get(path)
        assert r.status_code == 401
        assert r.json() == {"detail": "Please log in", "error_type": "AuthRequired"}


def test_page_redirects_to_login_with_next(monkeypatch: pytest.MonkeyPatch) -> None:
    client = make_client(monkeypatch)
    r = client.get("/some/page?a=1")
    assert r.status_code == 303
    assert r.headers["location"] == "/login?next=%2Fsome%2Fpage%3Fa%3D1"


def test_login_page_is_public(monkeypatch: pytest.MonkeyPatch) -> None:
    r = make_client(monkeypatch).get("/api/auth/login?next=/x")
    assert r.status_code == 200
    assert "Continuous Strength Method" in r.text
    assert 'name="password"' in r.text


def test_wrong_password_rerenders_without_cookie(monkeypatch: pytest.MonkeyPatch) -> None:
    client = make_client(monkeypatch)
    r = client.post("/api/auth/login", data={"password": "nope", "next": "/"})
    assert "Wrong password" in r.text
    assert auth.COOKIE_NAME not in r.headers.get("set-cookie", "")
    assert auth.COOKIE_NAME not in client.cookies


def test_right_password_sets_cookie_and_redirects(monkeypatch: pytest.MonkeyPatch) -> None:
    client = make_client(monkeypatch)
    r = login(client, "/tab?x=1")
    assert r.status_code == 303
    assert r.headers["location"] == "/tab?x=1"
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie and "path=/" in cookie
    assert "secure" not in cookie
    assert client.get("/api/v1/grades").status_code == 200
    assert client.get("/api/auth/status").json() == {"enabled": True, "authenticated": True}


def test_cookie_secure_behind_https_proxy(monkeypatch: pytest.MonkeyPatch) -> None:
    client = make_client(monkeypatch)
    r = client.post(
        "/api/auth/login",
        data={"password": PW, "next": "/"},
        headers={"x-forwarded-proto": "https"},
    )
    assert "secure" in r.headers["set-cookie"].lower()


@pytest.mark.parametrize("bad", ["//evil.com", "https://evil.com", "/\\evil.com", ""])
def test_unsafe_next_goes_home(monkeypatch: pytest.MonkeyPatch, bad: str) -> None:
    assert login(make_client(monkeypatch), bad).headers["location"] == "/"


def test_tampered_and_expired_tokens_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    client = make_client(monkeypatch)
    config = client.app.state.auth  # type: ignore[attr-defined]
    good = auth.make_token(config)
    issued, sig = good.split(".")
    other = auth.make_token(auth.AuthConfig(password=PW, key=b"other-key"))
    expired = auth.make_token(config, now=time.time() - auth.SESSION_SECONDS - 10)
    bad_tokens = (
        f"{int(issued) + 1}.{sig}",
        f"{issued}.{'0' * 64}",
        other,
        expired,
        "garbage",
        "x.y",
    )
    for token in bad_tokens:
        client.cookies.clear()
        client.cookies.set(auth.COOKIE_NAME, token)
        assert client.get("/api/v1/grades").status_code == 401, token
    client.cookies.clear()
    client.cookies.set(auth.COOKIE_NAME, good)
    assert client.get("/api/v1/grades").status_code == 200


def test_explicit_secret_changes_signing_key(monkeypatch: pytest.MonkeyPatch) -> None:
    a = make_client(monkeypatch).app.state.auth  # type: ignore[attr-defined]
    b = make_client(monkeypatch, STAINLESS_CSM_SECRET="s3cret").app.state.auth  # type: ignore[attr-defined]
    assert not auth.verify_token(b, auth.make_token(a))


def test_logout_clears_cookie(monkeypatch: pytest.MonkeyPatch) -> None:
    client = make_client(monkeypatch)
    login(client)
    r = client.post("/api/auth/logout")
    assert r.status_code == 303
    assert r.headers["location"] == "/login"
    assert auth.COOKIE_NAME not in client.cookies
    assert client.get("/api/v1/grades").status_code == 401


def test_root_aliases_and_api_paths_share_handlers(monkeypatch: pytest.MonkeyPatch) -> None:
    client = make_client(monkeypatch)
    assert client.get("/login?next=/x").status_code == 200  # public, no session
    assert client.get("/api/auth/login").status_code == 200
    r = client.post("/login", data={"password": "bad"})
    assert "Wrong password" in r.text
    r = client.post("/login", data={"password": PW, "next": "/a"})
    assert r.status_code == 303 and r.headers["location"] == "/a"
    assert client.get("/api/v1/grades").status_code == 200
    r = client.post("/logout")
    assert r.status_code == 303 and r.headers["location"] == "/login"
    assert client.get("/api/v1/grades").status_code == 401


def test_status_when_logged_out(monkeypatch: pytest.MonkeyPatch) -> None:
    r = make_client(monkeypatch).get("/api/auth/status")
    assert r.json() == {"enabled": True, "authenticated": False}


@pytest.mark.parametrize("target", ["/\t/evil.com", "/\n/evil.com", "/\x00x", "/\x7f"])
def test_safe_next_rejects_control_characters(target: str) -> None:
    from stainless_csm.api.auth import safe_next

    assert safe_next(target) == "/"
