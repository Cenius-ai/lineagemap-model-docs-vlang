"""Server-side sessions.

The cookie carries an opaque random token, signed with SESSION_SECRET so a
tampered or malformed cookie is rejected before it reaches the database. The
real authority is the `sessions` row: it holds user_id, the CSRF token and an
expiry that is re-checked against the database on every request.
"""

import secrets
from datetime import datetime, timedelta, timezone

from itsdangerous import BadSignature, URLSafeSerializer

from . import config

_serializer = URLSafeSerializer(config.SESSION_SECRET, salt="lineagemap.session")


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(moment: datetime) -> str:
    return moment.replace(microsecond=0).isoformat()


def parse_iso(value: str) -> datetime:
    moment = datetime.fromisoformat(value)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment


def create_session(conn, user_id: int) -> tuple[str, str]:
    """Insert a session row and return (token, csrf_token)."""
    token = secrets.token_urlsafe(32)
    csrf_token = secrets.token_urlsafe(24)
    now = _now()
    conn.execute(
        "INSERT INTO sessions (id, user_id, csrf_token, created_at, expires_at)"
        " VALUES (?, ?, ?, ?, ?)",
        (token, user_id, csrf_token, _iso(now), _iso(now + timedelta(days=config.SESSION_TTL_DAYS))),
    )
    return token, csrf_token


def load_session(conn, cookie_value: str) -> dict | None:
    """Resolve a signed cookie value to a live session, deleting expired rows."""
    try:
        token = _serializer.loads(cookie_value)
    except BadSignature:
        return None
    if not isinstance(token, str):
        return None

    row = conn.execute(
        "SELECT s.id, s.user_id, s.csrf_token, s.expires_at, u.email"
        " FROM sessions s JOIN users u ON u.id = s.user_id WHERE s.id = ?",
        (token,),
    ).fetchone()
    if row is None:
        return None
    if parse_iso(row["expires_at"]) <= _now():
        conn.execute("DELETE FROM sessions WHERE id = ?", (token,))
        return None
    return {
        "token": row["id"],
        "user_id": row["user_id"],
        "csrf_token": row["csrf_token"],
        "email": row["email"],
        "expires_at": row["expires_at"],
    }


def delete_session(conn, token: str) -> None:
    conn.execute("DELETE FROM sessions WHERE id = ?", (token,))


def encode_cookie(token: str) -> str:
    return _serializer.dumps(token)


def sign_csrf_token(token: str) -> str:
    """Sign the double-submit CSRF token stored in the anonymous cookie."""
    return _serializer.dumps(token)


def unsign_csrf_token(raw: str) -> str | None:
    try:
        token = _serializer.loads(raw)
    except BadSignature:
        return None
    return token if isinstance(token, str) and token else None


def set_session_cookie(response, token: str) -> None:
    response.set_cookie(
        config.SESSION_COOKIE,
        encode_cookie(token),
        max_age=config.SESSION_TTL_DAYS * 24 * 3600,
        httponly=True,
        samesite="lax",
        path="/",
    )


def clear_session_cookie(response) -> None:
    response.delete_cookie(config.SESSION_COOKIE, path="/")
