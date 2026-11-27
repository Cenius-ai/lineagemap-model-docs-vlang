"""Runtime configuration.

Every value is read from the environment with a working default so a fresh
clone boots with no `.env` file at all.
"""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "app" / "static"
TEMPLATES_DIR = BASE_DIR / "app" / "templates"

# The SQLite file lives in the project root. Overridable, never absolute-by-default.
DB_PATH = os.environ.get("LINEAGEMAP_DB") or str(BASE_DIR / "lineagemap.db")

# Used to sign the session cookie (itsdangerous). Dev fallback keeps a bare
# `uvicorn app.main:app` working; set SESSION_SECRET to rotate it.
SESSION_SECRET = os.environ.get("SESSION_SECRET") or "cenius-dev-7d3f1a9c4e8b2056"

SESSION_TTL_DAYS = 7
SESSION_COOKIE = "lineagemap_session"
CSRF_COOKIE = "lineagemap_csrf"

DEMO_EMAIL = "cenius@cenius.ai"
DEMO_USERNAME = "cenius"
DEMO_PASSWORD = "cenius"

PRODUCT_NAME = "Lineagemap Model Docs"
