"""The single auth gate used by every protected route.

A request is authenticated only when its signed session cookie resolves to a
row in `sessions` whose `expires_at` is still in the future. Expired rows are
deleted on sight and the cookie is cleared, so expiry is enforced server-side
rather than trusted from the browser.
"""

import functools
import hmac
import secrets
from urllib.parse import quote

from starlette.responses import JSONResponse, RedirectResponse

from . import config, sessions
from .db import get_conn


def authenticate(request) -> dict | None:
    """Return the live session dict for this request, or None."""
    raw = request.cookies.get(config.SESSION_COOKIE)
    if not raw:
        return None
    with get_conn() as conn:
        session = sessions.load_session(conn, raw)
    if session is None:
        request.state.session_expired = True
    return session


def login_redirect(request) -> RedirectResponse:
    """Send an unauthenticated page request to the sign-in page, remembering where it was going."""
    target = request.url.path
    if request.url.query:
        target = f"{target}?{request.url.query}"
    expired = bool(getattr(request.state, "session_expired", False))
    params = []
    if expired:
        params.append("expired=1")
    if target not in ("", "/"):
        params.append(f"next={quote(target, safe='/?=&')}")
    url = "/login" + (f"?{'&'.join(params)}" if params else "")
    response = RedirectResponse(url, status_code=303)
    if expired:
        sessions.clear_session_cookie(response)
    return response


def protected(endpoint):
    """Gate a route: page requests redirect to /login, /api requests get 401 JSON."""

    @functools.wraps(endpoint)
    async def wrapper(request):
        session = authenticate(request)
        if session is None:
            if request.url.path.startswith("/api/"):
                return JSONResponse(
                    {"detail": "authentication required"}, status_code=401
                )
            return login_redirect(request)
        request.state.user = session
        return await endpoint(request)

    return wrapper


def csrf_token(request) -> tuple[str, bool]:
    """Return (token, freshly_minted) for the form being rendered."""
    user = getattr(request.state, "user", None)
    if user:
        return user["csrf_token"], False
    raw = request.cookies.get(config.CSRF_COOKIE)
    if raw:
        token = sessions.unsign_csrf_token(raw)
        if token:
            return token, False
    return secrets.token_urlsafe(24), True


def verify_csrf(request, submitted: str | None) -> bool:
    """Compare a submitted form token against the session (or cookie) token."""
    if not submitted:
        return False
    expected, _ = csrf_token(request)
    return hmac.compare_digest(str(submitted), str(expected))
