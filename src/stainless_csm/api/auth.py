"""Single shared-password login.

The password comes from the environment variable STAINLESS_CSM_PASSWORD (never from code). When it
is set, every page and API call needs a signed session cookie. When it is not set, auth is off
(local development, tests) unless the app runs in production, where it refuses to start.
"""

import asyncio
import hashlib
import hmac
import html
import logging
import os
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from urllib.parse import parse_qs, quote

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response

logger = logging.getLogger(__name__)

COOKIE_NAME = "csm_session"
SESSION_SECONDS = 7 * 24 * 3600
LOGIN_PATH = "/login"
_KEY_LABEL = b"stainless-csm/session/v1"
_warned = False


class AuthConfigError(RuntimeError):
    """Raised at start-up when production has no password configured."""


@dataclass(frozen=True)
class AuthConfig:
    password: str | None
    key: bytes

    @property
    def enabled(self) -> bool:
        return self.password is not None


def _is_production() -> bool:
    return bool(os.environ.get("VERCEL")) or os.environ.get("STAINLESS_CSM_ENV") == "production"


def load_config() -> AuthConfig:
    """Read the environment. Raises AuthConfigError in production without a password."""
    global _warned
    password = os.environ.get("STAINLESS_CSM_PASSWORD") or None
    if password is None:
        if _is_production():
            raise AuthConfigError(
                "STAINLESS_CSM_PASSWORD is not set. Refusing to start in production without a "
                "password: set it in the environment (or unset VERCEL and "
                "STAINLESS_CSM_ENV=production for local use)."
            )
        if not _warned:
            logger.warning("STAINLESS_CSM_PASSWORD is not set: login is DISABLED (dev only).")
            _warned = True
        return AuthConfig(password=None, key=b"")
    secret = os.environ.get("STAINLESS_CSM_SECRET")
    if secret:
        key = secret.encode()
    else:
        key = hmac.new(password.encode(), _KEY_LABEL, hashlib.sha256).digest()
    return AuthConfig(password=password, key=key)


def _sign(key: bytes, issued: str) -> str:
    return hmac.new(key, issued.encode(), hashlib.sha256).hexdigest()


def make_token(config: AuthConfig, now: float | None = None) -> str:
    issued = str(int(time.time() if now is None else now))
    return f"{issued}.{_sign(config.key, issued)}"


def verify_token(config: AuthConfig, token: str | None, now: float | None = None) -> bool:
    if not config.enabled or not token or "." not in token:
        return False
    issued, _, signature = token.partition(".")
    if not hmac.compare_digest(signature, _sign(config.key, issued)):
        return False
    try:
        age = (time.time() if now is None else now) - int(issued)
    except ValueError:
        return False
    return -60 <= age <= SESSION_SECONDS


def safe_next(target: str | None) -> str:
    """Only a relative path on this site is allowed as the post-login destination."""
    if (
        target
        and target.startswith("/")
        and not target.startswith(("//", "/\\"))
        # browsers drop tabs and newlines, so "/\t/evil.com" would become "//evil.com"
        and not any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in target)
    ):
        return target
    return "/"


def _is_https(request: Request) -> bool:
    proto = request.headers.get("x-forwarded-proto", request.url.scheme)
    return proto.split(",")[0].strip().lower() == "https"


def is_authenticated(request: Request) -> bool:
    config: AuthConfig = request.app.state.auth
    return verify_token(config, request.cookies.get(COOKIE_NAME))


_PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Log in</title>
<style>
*{box-sizing:border-box}
body{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;padding:16px;
background:#f3f5f7;color:#1c2630;font:16px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main{width:100%;max-width:380px;background:#fff;border:1px solid #d8dee4;border-radius:10px;
padding:28px 24px;box-shadow:0 2px 12px rgba(20,30,40,.06)}
h1{font-size:1.15rem;line-height:1.3;margin:0 0 4px}
p{margin:0 0 20px;color:#5b6772;font-size:.9rem}
label{display:block;font-weight:600;font-size:.9rem;margin-bottom:6px}
input[type=password]{width:100%;padding:10px 12px;font:inherit;border:1px solid #aeb8c2;
border-radius:6px}
input[type=password]:focus{outline:2px solid #2b6cb0;outline-offset:1px;border-color:#2b6cb0}
button{margin-top:16px;width:100%;padding:10px;font:inherit;font-weight:600;color:#fff;
background:#1f4e79;border:0;border-radius:6px;cursor:pointer}
button:hover{background:#173d5f}
.err{min-height:1.4em;margin:12px 0 0;color:#b42318;font-size:.9rem}
</style></head><body><main>
<h1>Stainless steel: Continuous Strength Method</h1>
<p>Enter the password to continue.</p>
<form method="post" action="/login">
<input type="hidden" name="next" value="__NEXT__">
<label for="password">Password</label>
<input id="password" name="password" type="password"
 autocomplete="current-password" autofocus required>
<div class="err" role="alert">__ERROR__</div>
<button type="submit">Log in</button>
</form></main></body></html>"""


def render_login(next_path: str, error: str = "", status_code: int = 200) -> HTMLResponse:
    body = _PAGE.replace("__NEXT__", html.escape(next_path, quote=True)).replace(
        "__ERROR__", html.escape(error)
    )
    return HTMLResponse(body, status_code=status_code, headers={"Cache-Control": "no-store"})


router = APIRouter(include_in_schema=False)


@router.get("/login", response_class=HTMLResponse)
@router.get("/api/auth/login", response_class=HTMLResponse)
async def login_page(request: Request, next: str = "/") -> Response:
    if not request.app.state.auth.enabled or is_authenticated(request):
        return RedirectResponse(safe_next(next), status_code=303)
    return render_login(safe_next(next))


@router.post("/login")
@router.post("/api/auth/login")
async def login(request: Request) -> Response:
    # The form is application/x-www-form-urlencoded; parsed by hand so that no
    # python-multipart dependency is needed.
    form = parse_qs((await request.body()).decode("utf-8", "replace"), keep_blank_values=True)
    password = form.get("password", [""])[0]
    config: AuthConfig = request.app.state.auth
    target = safe_next(form.get("next", ["/"])[0])
    if config.password is None:
        return RedirectResponse(target, status_code=303)
    ok = hmac.compare_digest(
        hashlib.sha256(password.encode()).digest(),
        hashlib.sha256(config.password.encode()).digest(),
    )
    if not ok:
        await asyncio.sleep(0.5)  # slows down guessing without blocking the server
        return render_login(target, "Wrong password", status_code=401)
    response = RedirectResponse(target, status_code=303)
    response.set_cookie(
        COOKIE_NAME,
        make_token(config),
        max_age=SESSION_SECONDS,
        path="/",
        httponly=True,
        samesite="lax",
        secure=_is_https(request),
    )
    return response


@router.post("/logout")
@router.post("/api/auth/logout")
async def logout(request: Request) -> Response:
    response = RedirectResponse(LOGIN_PATH, status_code=303)
    response.delete_cookie(
        COOKIE_NAME, path="/", httponly=True, samesite="lax", secure=_is_https(request)
    )
    return response


@router.get("/api/auth/status")
async def status(request: Request) -> dict[str, bool]:
    config: AuthConfig = request.app.state.auth
    return {
        "enabled": config.enabled,
        "authenticated": (not config.enabled) or is_authenticated(request),
    }


_PUBLIC_PATHS = ("/login", "/logout")
_API_PREFIXES = ("/api/", "/docs", "/redoc", "/openapi.json")


async def auth_middleware(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    path = request.url.path
    if path in _PUBLIC_PATHS or path.startswith("/api/auth/") or is_authenticated(request):
        return await call_next(request)
    if path.startswith(_API_PREFIXES):
        return JSONResponse(
            status_code=401, content={"detail": "Please log in", "error_type": "AuthRequired"}
        )
    target = path + (f"?{request.url.query}" if request.url.query else "")
    return RedirectResponse(f"{LOGIN_PATH}?next={quote(target, safe='')}", status_code=303)
