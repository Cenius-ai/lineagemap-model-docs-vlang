"""Template rendering shared by every route.

`render` owns the context every page needs (signed-in identity, CSRF token,
flash message, active nav item) so templates never have to guess.
"""

from datetime import datetime, timezone

from starlette.templating import Jinja2Templates

from . import config, guard, sessions
from .repos.columns import DATA_TYPES

templates = Jinja2Templates(directory=str(config.TEMPLATES_DIR))

MESSAGES = {
    "deleted": "Model deleted.",
    "saved": "Model saved.",
    "signed_out": "You have been signed out.",
}


def humanize_ago(value: str | None) -> str:
    """Render an ISO-8601 UTC timestamp as a short human phrase."""
    if not value:
        return "never"
    try:
        moment = sessions.parse_iso(value)
    except ValueError:
        return value
    now = datetime.now(timezone.utc)
    seconds = int((now - moment).total_seconds())
    if seconds < 60:
        return "just now"
    if seconds < 3600:
        return f"{seconds // 60} min ago"
    if seconds < 86400:
        hours = seconds // 3600
        return f"{hours} hour{'s' if hours != 1 else ''} ago"
    if seconds < 7 * 86400:
        days = seconds // 86400
        return f"{days} day{'s' if days != 1 else ''} ago"
    return moment.strftime("%d %b %Y")


def active_nav(path: str) -> str:
    if path.startswith("/models"):
        return "catalog"
    return "overview"


templates.env.filters["ago"] = humanize_ago
templates.env.globals["product_name"] = config.PRODUCT_NAME
templates.env.globals["data_types"] = DATA_TYPES


def render(request, template_name: str, status_code: int = 200, headers=None, **context):
    user = getattr(request.state, "user", None)
    token, minted = guard.csrf_token(request)
    payload = {
        "user": user,
        "csrf_token": token,
        "message": MESSAGES.get(request.query_params.get("msg", "")),
        "demo_email": config.DEMO_EMAIL,
        "demo_password": config.DEMO_PASSWORD,
        "active_nav": context.pop("active_nav", active_nav(request.url.path)),
        "query": request.query_params.get("q", ""),
        "page_title": context.pop("page_title", None),
    }
    payload.update(context)
    response = templates.TemplateResponse(
        request, template_name, payload, status_code=status_code, headers=headers
    )
    if minted:
        response.set_cookie(
            config.CSRF_COOKIE,
            sessions.sign_csrf_token(token),
            max_age=6 * 3600,
            httponly=True,
            samesite="lax",
            path="/",
        )
    return response


def not_found(request, detail: str | None = None):
    """The in-app 404 page: same shell, a way back to the catalog."""
    return render(
        request,
        "404.html",
        status_code=404,
        detail=detail or "We could not find the page you asked for.",
        page_title="Not found",
    )


def error_page(request, detail: str | None = None, status_code: int = 500):
    """A generic error page. Internal detail stays in the server log."""
    return render(
        request,
        "error.html",
        status_code=status_code,
        detail=detail or "Something went wrong on our side.",
        page_title="Error",
    )
