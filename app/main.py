"""Lineagemap Model Docs — Starlette application entrypoint.

Run it with:
    uvicorn app.main:app --host 0.0.0.0 --port 8000

On startup the schema is created if missing and the demo accounts plus the
seeded catalog are inserted idempotently, so a fresh clone serves a populated
catalog on the first request.
"""

import logging
import os
from contextlib import asynccontextmanager

from starlette.applications import Starlette
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware import Middleware
from starlette.requests import Request
from starlette.responses import FileResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

from . import config, views
from .routes import api
from .routes import auth as auth_routes
from .routes import catalog, model_delete, model_detail, model_edit, overview
from .seed import seed_all

logging.basicConfig(
    level=os.environ.get("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("lineagemap")

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Content-Security-Policy": (
        "default-src 'self'; img-src 'self' data:; style-src 'self'; "
        "script-src 'self'; font-src 'self'; base-uri 'none'; "
        "form-action 'self'; frame-ancestors 'none'"
    ),
}


class SecurityHeadersMiddleware:
    """Attach the response hardening headers to every HTTP response."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_with_headers(message):
            if message["type"] == "http.response.start":
                headers = message.setdefault("headers", [])
                existing = {key.decode("latin-1").lower() for key, _ in headers}
                for name, value in SECURITY_HEADERS.items():
                    if name.lower() not in existing:
                        headers.append((name.encode("latin-1"), value.encode("latin-1")))
            await send(message)

        await self.app(scope, receive, send_with_headers)


@asynccontextmanager
async def lifespan(app):
    """Create the schema, seed idempotently, then serve."""
    try:
        users, models = seed_all()
    except Exception:
        logger.exception("startup failed while preparing the database")
        raise
    if users or models:
        logger.info(
            "seeded %s account(s) and %s model(s) into %s", users, models, config.DB_PATH
        )
    else:
        logger.info("catalog already seeded at %s", config.DB_PATH)
    yield
    logger.info("lineagemap shutting down")


async def favicon(request):
    return FileResponse(config.STATIC_DIR / "favicon.svg", media_type="image/svg+xml")


async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    if exc.status_code == 404:
        return views.not_found(request)
    if exc.status_code == 401:
        return views.error_page(
            request, "You need to sign in to view that page.", status_code=401
        )
    return views.error_page(request, exc.detail or "Request failed.", status_code=exc.status_code)


async def server_error_handler(request: Request, exc: Exception):
    logger.exception("unhandled error on %s %s", request.method, request.url.path)
    return views.error_page(
        request, "Something went wrong while loading this page. Try again.", status_code=500
    )


routes = [
    Route("/api/health", api.health, methods=["GET"]),
    Route("/api/search", api.search, methods=["GET"]),
    Route("/login", auth_routes.login_page, methods=["GET"]),
    Route("/login", auth_routes.login_submit, methods=["POST"]),
    Route("/signup", auth_routes.signup_page, methods=["GET"]),
    Route("/signup", auth_routes.signup_submit, methods=["POST"]),
    Route("/logout", auth_routes.logout, methods=["POST"]),
    Route("/", overview.overview, methods=["GET"]),
    Route("/models", catalog.index, methods=["GET"]),
    Route("/models", catalog.create, methods=["POST"]),
    Route("/models/new", catalog.new_form, methods=["GET"]),
    Route("/models/{model_id:int}/edit", model_edit.edit_form, methods=["GET"]),
    Route("/models/{model_id:int}/delete", model_delete.confirm, methods=["GET"]),
    Route("/models/{model_id:int}/delete", model_delete.delete, methods=["POST"]),
    Route("/models/{model_id:int}", model_edit.update, methods=["POST"]),
    Route("/models/{model_id:int}", model_detail.detail, methods=["GET"]),
    Route("/favicon.ico", favicon),
    Mount("/static", app=StaticFiles(directory=str(config.STATIC_DIR)), name="static"),
]

app = Starlette(
    routes=routes,
    middleware=[Middleware(SecurityHeadersMiddleware)],
    exception_handlers={
        StarletteHTTPException: http_exception_handler,
        Exception: server_error_handler,
    },
    lifespan=lifespan,
)


def run() -> None:
    """Convenience runner: `python -m app.main`."""
    import uvicorn

    port = int(os.environ.get("PORT", "8000"))
    uvicorn.run("app.main:app", host="0.0.0.0", port=port)


if __name__ == "__main__":
    run()
