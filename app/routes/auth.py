"""Sign-up, sign-in and sign-out backed by server-side sessions."""

import sqlite3

from starlette.responses import RedirectResponse

from .. import auth, guard, ratelimit, sessions, views
from ..db import get_conn, utc_now_iso

GENERIC_LOGIN_ERROR = "Email or password is incorrect."
DUPLICATE_EMAIL_ERROR = "That email is already registered. Try signing in instead."
LOCKED_ERROR = "Too many sign-in attempts for this account. Wait a minute and try again."


def safe_next(value: str | None) -> str:
    """Only allow same-site redirect targets."""
    if value and value.startswith("/") and not value.startswith("//"):
        return value
    return "/"


def find_user_for_login(conn, identifier: str):
    row = conn.execute(
        "SELECT id, email, password_hash FROM users WHERE email = ?", (identifier,)
    ).fetchone()
    if row is None and "@" not in identifier and identifier:
        # Accept the demo username (`cenius`) as well as the full email address.
        row = conn.execute(
            "SELECT id, email, password_hash FROM users u"
            " WHERE lower(substr(u.email, 1, instr(u.email, '@') - 1)) = lower(?)"
            " ORDER BY u.id LIMIT 1",
            (identifier,),
        ).fetchone()
    return row


def start_session(response, user_id: int):
    with get_conn() as conn:
        token, _csrf = sessions.create_session(conn, user_id)
    sessions.set_session_cookie(response, token)
    return response


def _login_context(request) -> dict:
    return {
        "form": {"email": ""},
        "errors": {},
        "next_url": safe_next(request.query_params.get("next")),
        "expired": request.query_params.get("expired") == "1",
        "page_title": "Sign in",
    }


async def login_page(request):
    if guard.authenticate(request):
        return RedirectResponse("/", status_code=303)
    return views.render(request, "login.html", **_login_context(request))


async def login_submit(request):
    form = await request.form()
    email = (form.get("email") or "").strip()
    password = form.get("password") or ""
    next_url = safe_next(form.get("next"))

    if not guard.verify_csrf(request, form.get("csrf_token")):
        context = _login_context(request)
        context["form"] = {"email": email}
        context["errors"] = {"form": "Your sign-in form expired. Please try again."}
        return views.render(request, "login.html", **context)

    client_ip = request.client.host if request.client else "unknown"
    attempt_key = f"{client_ip}|{email.lower()}"
    if ratelimit.is_locked(attempt_key):
        context = _login_context(request)
        context["form"] = {"email": email}
        context["errors"] = {"form": LOCKED_ERROR}
        return views.render(
            request,
            "login.html",
            status_code=429,
            headers={"Retry-After": str(ratelimit.WINDOW_SECONDS)},
            **context,
        )

    with get_conn() as conn:
        user = find_user_for_login(conn, email)

    if user is None:
        auth.verify_password(password, None)  # keep the timing flat
        valid = False
    else:
        valid = auth.verify_password(password, user["password_hash"])
    if not valid:
        ratelimit.record_failure(attempt_key)
        context = _login_context(request)
        context["form"] = {"email": email}
        context["errors"] = {"form": GENERIC_LOGIN_ERROR}
        return views.render(request, "login.html", **context)

    ratelimit.clear(attempt_key)
    return start_session(RedirectResponse(next_url, status_code=303), user["id"])


async def signup_page(request):
    if guard.authenticate(request):
        return RedirectResponse("/", status_code=303)
    return views.render(
        request, "signup.html", form={"email": ""}, errors={}, page_title="Create account"
    )


async def signup_submit(request):
    form = await request.form()
    email = (form.get("email") or "").strip().lower()
    password = form.get("password") or ""

    if not guard.verify_csrf(request, form.get("csrf_token")):
        return views.render(
            request,
            "signup.html",
            form={"email": email},
            errors={"form": "Your form expired. Please try again."},
            page_title="Create account",
        )

    errors: dict[str, str] = {}
    email_error = auth.validate_email(email)
    if email_error:
        errors["email"] = email_error
    password_error = auth.validate_password(password)
    if password_error:
        errors["password"] = password_error

    user_id = None
    if not errors:
        with get_conn() as conn:
            existing = conn.execute(
                "SELECT 1 FROM users WHERE email = ?", (email,)
            ).fetchone()
            if existing:
                errors["email"] = DUPLICATE_EMAIL_ERROR
            else:
                try:
                    cursor = conn.execute(
                        "INSERT INTO users (email, password_hash, created_at) VALUES (?, ?, ?)",
                        (email, auth.hash_password(password), utc_now_iso()),
                    )
                    user_id = int(cursor.lastrowid)
                except sqlite3.IntegrityError:
                    errors["email"] = DUPLICATE_EMAIL_ERROR

    if errors:
        return views.render(
            request,
            "signup.html",
            form={"email": email},
            errors=errors,
            page_title="Create account",
        )

    return start_session(RedirectResponse("/", status_code=303), user_id)


@guard.protected
async def logout(request):
    form = await request.form()
    if guard.verify_csrf(request, form.get("csrf_token")):
        with get_conn() as conn:
            sessions.delete_session(conn, request.state.user["token"])
    response = RedirectResponse("/login?msg=signed_out", status_code=303)
    sessions.clear_session_cookie(response)
    return response
