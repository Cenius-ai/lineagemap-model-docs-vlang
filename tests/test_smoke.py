"""Smoke and behaviour tests: health, auth, search, model CRUD and cascades.

These run against a throwaway SQLite file (see conftest.py) that is created and
seeded by the app's own startup path, so the tests exercise the same code the
running server uses.
"""

import re
from datetime import datetime, timedelta, timezone

from app.db import get_conn

CSRF_RE = re.compile(r'name="csrf_token" value="([^"]+)"')
DEMO_EMAIL = "cenius@cenius.ai"
DEMO_PASSWORD = "cenius"


def csrf_from(html: str) -> str:
    match = CSRF_RE.search(html)
    assert match, "form is missing a csrf_token field"
    return match.group(1)


def sign_in(client, email=DEMO_EMAIL, password=DEMO_PASSWORD):
    page = client.get("/login")
    token = csrf_from(page.text)
    return client.post(
        "/login",
        data={"csrf_token": token, "email": email, "password": password, "next": "/"},
        follow_redirects=False,
    )


def model_id_by_name(name: str) -> int:
    with get_conn() as conn:
        row = conn.execute("SELECT id FROM models WHERE name = ?", (name,)).fetchone()
    assert row is not None, f"model {name} is missing from the seeded catalog"
    return int(row["id"])


# --------------------------------------------------------------------------
# Health and unauthenticated access
# --------------------------------------------------------------------------


def test_health_endpoint(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_root_redirects_to_login_when_signed_out(client):
    response = client.get("/", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/login"


def test_protected_page_redirects_and_keeps_target(client):
    response = client.get("/models", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"].startswith("/login?next=")


def test_api_search_is_401_json_when_signed_out(client):
    response = client.get("/api/search?q=orders", follow_redirects=False)
    assert response.status_code == 401
    assert response.json()["detail"]


def test_unknown_path_renders_the_404_page(client):
    sign_in(client)
    response = client.get("/no-such-page")
    assert response.status_code == 404
    assert "page not found" in response.text.lower()
    assert "back to the catalog" in response.text.lower()


# --------------------------------------------------------------------------
# Authentication
# --------------------------------------------------------------------------


def test_login_page_shows_the_demo_credentials(client):
    response = client.get("/login")
    assert response.status_code == 200
    assert DEMO_EMAIL in response.text
    assert DEMO_PASSWORD in response.text


def test_demo_sign_in_reaches_the_overview(client):
    response = sign_in(client)
    assert response.status_code == 303
    assert response.headers["location"] == "/"
    overview = client.get("/")
    assert overview.status_code == 200
    assert "recently updated" in overview.text
    assert DEMO_EMAIL in overview.text


def test_sign_in_accepts_the_demo_username(client):
    response = sign_in(client, email="cenius")
    assert response.status_code == 303
    assert response.headers["location"] == "/"


def test_wrong_password_uses_one_generic_message(client):
    response = sign_in(client, password="wrong-password")
    assert response.status_code == 200
    assert "Email or password is incorrect." in response.text
    # no session was created, so the catalog still redirects to the login page
    assert client.get("/models", follow_redirects=False).status_code == 303


def test_unknown_email_uses_the_same_message(client):
    response = sign_in(client, email="nobody@example.com", password="whatever12")
    assert "Email or password is incorrect." in response.text


def test_signup_creates_an_account_and_signs_in(client):
    page = client.post(
        "/signup",
        data={
            "csrf_token": csrf_from(client.get("/signup").text),
            "email": "Analyst@Example.com",
            "password": "longenough1",
        },
        follow_redirects=False,
    )
    assert page.status_code == 303
    assert page.headers["location"] == "/"
    assert client.get("/").status_code == 200


def test_signup_rejects_a_duplicate_email_at_the_field(client):
    client.get("/signup")
    response = client.post(
        "/signup",
        data={
            "csrf_token": csrf_from(client.get("/signup").text),
            "email": DEMO_EMAIL,
            "password": "longenough1",
        },
    )
    assert response.status_code == 200
    assert "already registered" in response.text


def test_signup_validates_email_and_password_length(client):
    response = client.post(
        "/signup",
        data={
            "csrf_token": csrf_from(client.get("/signup").text),
            "email": "not-an-email",
            "password": "short",
        },
    )
    assert "Enter a valid email address" in response.text
    assert "at least 8 characters" in response.text


def test_sign_out_clears_the_session(client):
    sign_in(client)
    token = csrf_from(client.get("/").text)
    response = client.post(
        "/logout", data={"csrf_token": token}, follow_redirects=False
    )
    assert response.status_code == 303
    assert response.headers["location"].startswith("/login")
    assert client.get("/", follow_redirects=False).status_code == 303


def test_expired_session_is_rejected_and_deleted(client):
    with get_conn() as conn:
        conn.execute("DELETE FROM sessions")
    sign_in(client)
    with get_conn() as conn:
        expired = (
            datetime.now(timezone.utc) - timedelta(minutes=5)
        ).replace(microsecond=0).isoformat()
        conn.execute("UPDATE sessions SET expires_at = ?", (expired,))

    response = client.get("/models", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"].startswith("/login")
    with get_conn() as conn:
        remaining = conn.execute("SELECT COUNT(*) AS n FROM sessions").fetchone()["n"]
    assert remaining == 0


def test_post_without_csrf_token_is_refused(client):
    sign_in(client)
    response = client.post(
        "/models",
        data={
            "name": "csrf_should_block",
            "schema_name": "marts",
            "description": "",
            "col_name": ["id"],
            "col_type": ["integer"],
            "col_description": [""],
            "col_id": [""],
        },
    )
    assert response.status_code == 200
    assert "form expired" in response.text.lower()
    assert client.get("/models?q=csrf_should_block").text.count("csrf_should_block") >= 1
    with get_conn() as conn:
        row = conn.execute(
            "SELECT id FROM models WHERE name = ?", ("csrf_should_block",)
        ).fetchone()
    assert row is None


def test_password_is_stored_hashed(client):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT password_hash FROM users WHERE email = ?", (DEMO_EMAIL,)
        ).fetchone()
    assert row is not None
    assert row["password_hash"].startswith("pbkdf2_sha256$")
    assert DEMO_PASSWORD not in row["password_hash"]


# --------------------------------------------------------------------------
# Overview and catalog
# --------------------------------------------------------------------------


def test_overview_shows_counts_and_recent_models(client):
    sign_in(client)
    response = client.get("/")
    assert response.status_code == 200
    assert "tests passing" in response.text
    assert "tests failing" in response.text
    assert "fct_orders" in response.text


def test_quick_search_hands_off_to_the_catalog(client):
    sign_in(client)
    response = client.get("/models", params={"q": "revenue"})
    assert response.status_code == 200
    assert 'value="revenue"' in response.text
    assert "mart_revenue_monthly" in response.text


def test_catalog_lists_every_model_with_column_counts(client):
    sign_in(client)
    response = client.get("/models")
    assert response.status_code == 200
    for name in ("stg_orders", "fct_orders", "dim_customers", "mart_revenue_monthly"):
        assert name in response.text


def test_search_matches_model_names_and_lists_matched_columns(client):
    sign_in(client)
    response = client.get("/models", params={"q": "customer"})
    assert response.status_code == 200
    assert "dim_customers" in response.text
    assert "stg_events" in response.text  # matched only through its customer_id column
    assert "customer_id" in response.text
    assert "clear search" in response.text


def test_search_matches_a_description_only(client):
    sign_in(client)
    response = client.get("/models", params={"q": "fulfilment throughput"})
    assert "ops_fulfillment_daily" in response.text
    assert "match-list" not in response.text


def test_search_without_results_names_the_query(client):
    sign_in(client)
    response = client.get("/models", params={"q": "zenithnothing"})
    assert response.status_code == 200
    assert "no models match" in response.text.lower()
    assert "zenithnothing" in response.text


def test_api_search_returns_models_with_matched_columns(client):
    sign_in(client)
    payload = client.get("/api/search", params={"q": "cents"}).json()
    assert payload["count"] > 0
    names = [row["name"] for row in payload["results"]]
    assert "stg_orders" in names
    matched = next(row for row in payload["results"] if row["name"] == "stg_orders")
    assert "gross_cents" in matched["matched_columns"]


# --------------------------------------------------------------------------
# Model detail: columns, tests, lineage
# --------------------------------------------------------------------------


def test_model_detail_renders_columns_tests_and_lineage(client):
    sign_in(client)
    model_id = model_id_by_name("int_orders_enriched")
    response = client.get(f"/models/{model_id}")
    assert response.status_code == 200
    body = response.text
    assert "customer_segment" in body
    assert "test results" in body
    assert "tests failing" in body
    # upstream and downstream links in both directions
    assert "stg_orders" in body
    assert "fct_orders" in body
    assert "No upstream models" not in body
    assert "No downstream models" not in body


def test_root_model_reports_no_upstream_models(client):
    sign_in(client)
    response = client.get(f"/models/{model_id_by_name('stg_payments')}")
    assert "No upstream models" in response.text
    assert "No downstream models" not in response.text


def test_leaf_model_reports_no_downstream_models(client):
    sign_in(client)
    response = client.get(f"/models/{model_id_by_name('mart_revenue_monthly')}")
    assert "No downstream models" in response.text


def test_unknown_model_id_renders_404(client):
    sign_in(client)
    response = client.get("/models/99999")
    assert response.status_code == 404
    assert "page not found" in response.text.lower()


def test_column_status_dots_reflect_latest_test(client):
    sign_in(client)
    response = client.get(f"/models/{model_id_by_name('mart_revenue_monthly')}")
    body = response.text
    assert "status is-fail" in body
    assert "status is-pass" in body


# --------------------------------------------------------------------------
# Create / edit / delete
# --------------------------------------------------------------------------


def create_model(client, name="ops_new_model"):
    token = csrf_from(client.get("/models/new").text)
    return client.post(
        "/models",
        data={
            "csrf_token": token,
            "name": name,
            "schema_name": "marts",
            "description": "A model created by the test suite.",
            "col_id": ["", ""],
            "col_name": ["id", "amount_cents"],
            "col_type": ["integer", "integer"],
            "col_description": ["Primary key.", "Amount in cents."],
        },
        follow_redirects=False,
    )


def test_create_model_persists_columns(client):
    sign_in(client)
    response = create_model(client)
    assert response.status_code == 303
    location = response.headers["location"]
    assert location.startswith("/models/")

    detail = client.get(location.split("?")[0])
    assert detail.status_code == 200
    assert "ops_new_model" in detail.text
    assert "amount_cents" in detail.text

    catalog = client.get("/models", params={"q": "ops_new_model"})
    assert "ops_new_model" in catalog.text


def test_create_model_rejects_a_duplicate_name(client):
    sign_in(client)
    response = create_model(client, name="fct_orders")
    assert response.status_code == 200
    assert "already taken" in response.text


def test_create_model_requires_a_name(client):
    sign_in(client)
    response = create_model(client, name="   ")
    assert response.status_code == 200
    assert "Enter a model name." in response.text


def test_create_model_accepts_a_plain_human_name(client):
    sign_in(client)
    response = create_model(client, name="Weekly Ops Report")
    assert response.status_code == 303
    detail = client.get(response.headers["location"].split("?")[0])
    assert "Weekly Ops Report" in detail.text


def test_edit_form_is_prefilled(client):
    sign_in(client)
    model_id = model_id_by_name("fct_orders")
    response = client.get(f"/models/{model_id}/edit")
    assert response.status_code == 200
    assert 'value="fct_orders"' in response.text
    assert 'value="order_key"' in response.text


def test_edit_renames_a_column_and_keeps_its_test_status(client):
    sign_in(client)
    model_id = model_id_by_name("fct_orders")
    with get_conn() as conn:
        column = conn.execute(
            "SELECT id FROM columns WHERE model_id = ? AND name = 'order_key'",
            (model_id,),
        ).fetchone()
    assert column is not None

    token = csrf_from(client.get(f"/models/{model_id}/edit").text)
    response = client.post(
        f"/models/{model_id}",
        data={
            "csrf_token": token,
            "name": "fct_orders",
            "schema_name": "marts",
            "description": "Order-level fact table with revenue split.",
            "col_id": [str(column["id"]), ""],
            "col_name": ["order_key_renamed", "added_column"],
            "col_type": ["integer", "text"],
            "col_description": ["Surrogate key for the order fact.", "Added by the test suite."],
        },
        follow_redirects=False,
    )
    assert response.status_code == 303

    with get_conn() as conn:
        kept = conn.execute(
            "SELECT id FROM columns WHERE model_id = ? AND name = 'order_key_renamed'",
            (model_id,),
        ).fetchone()
        tests = conn.execute(
            "SELECT COUNT(*) AS n FROM test_results WHERE column_id = ?",
            (column["id"],),
        ).fetchone()["n"]
    assert kept is not None and int(kept["id"]) == int(column["id"])
    assert tests >= 1

    detail = client.get(f"/models/{model_id}")
    assert "order_key_renamed" in detail.text
    assert "added_column" in detail.text


def test_removing_a_column_removes_its_tests(client):
    sign_in(client)
    model_id = model_id_by_name("dim_customers")
    with get_conn() as conn:
        column = conn.execute(
            "SELECT id FROM columns WHERE model_id = ? AND name = 'country_code'",
            (model_id,),
        ).fetchone()
    assert column is not None

    token = csrf_from(client.get(f"/models/{model_id}/edit").text)
    kept = _other_columns(model_id, column["id"])
    response = client.post(
        f"/models/{model_id}",
        data={
            "csrf_token": token,
            "name": "dim_customers",
            "schema_name": "marts",
            "description": "Customer dimension.",
            "col_id": kept["col_id"],
            "col_name": kept["col_name"],
            "col_type": kept["col_type"],
            "col_description": kept["col_description"],
        },
        follow_redirects=False,
    )
    assert response.status_code == 303
    with get_conn() as conn:
        gone = conn.execute(
            "SELECT COUNT(*) AS n FROM columns WHERE id = ?", (column["id"],)
        ).fetchone()["n"]
        orphan_tests = conn.execute(
            "SELECT COUNT(*) AS n FROM test_results WHERE column_id = ?",
            (column["id"],),
        ).fetchone()["n"]
    assert gone == 0
    assert orphan_tests == 0


def _other_columns(model_id: int, excluded_id: int):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, name, data_type, description FROM columns"
            " WHERE model_id = ? AND id != ? ORDER BY ordinal",
            (model_id, excluded_id),
        ).fetchall()
    return {
        "col_id": [str(row["id"]) for row in rows],
        "col_name": [row["name"] for row in rows],
        "col_type": [row["data_type"] for row in rows],
        "col_description": [row["description"] for row in rows],
    }


def test_delete_confirmation_names_the_model_and_impacts(client):
    sign_in(client)
    model_id = model_id_by_name("dim_customers")
    response = client.get(f"/models/{model_id}/delete")
    assert response.status_code == 200
    assert "dim_customers" in response.text
    assert "also removed" in response.text
    assert "lineage link" in response.text


def test_delete_removes_the_model_and_its_lineage(client):
    sign_in(client)
    upstream_id = model_id_by_name("stg_orders")
    model_id = model_id_by_name("int_orders_enriched")

    token = csrf_from(client.get(f"/models/{model_id}/delete").text)
    response = client.post(
        f"/models/{model_id}/delete",
        data={"csrf_token": token},
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert response.headers["location"].startswith("/models?msg=deleted")

    catalog = client.get("/models")
    assert "int_orders_enriched" not in catalog.text

    # the deleted model no longer appears as a downstream of stg_orders
    upstream = client.get(f"/models/{upstream_id}")
    assert upstream.status_code == 200
    assert "int_orders_enriched" not in upstream.text

    with get_conn() as conn:
        rows = conn.execute(
            "SELECT COUNT(*) AS n FROM lineage_edges"
            " WHERE upstream_model_id = ? OR downstream_model_id = ?",
            (model_id, model_id),
        ).fetchone()["n"]
        tests = conn.execute(
            "SELECT COUNT(*) AS n FROM test_results WHERE model_id = ?", (model_id,)
        ).fetchone()["n"]
    assert rows == 0
    assert tests == 0


def test_delete_confirmation_cancel_deletes_nothing(client):
    sign_in(client)
    model_id = model_id_by_name("ops_fulfillment_daily")
    response = client.get(f"/models/{model_id}/delete")
    assert "cancel" in response.text
    detail = client.get(f"/models/{model_id}")
    assert detail.status_code == 200


def test_delete_unknown_model_is_404(client):
    sign_in(client)
    response = client.get("/models/99999/delete")
    assert response.status_code == 404


# --------------------------------------------------------------------------
# Abuse protection
# --------------------------------------------------------------------------


def test_sign_in_locks_after_repeated_failures(client):
    from app import ratelimit

    ratelimit.reset_all()
    email = "lockcheck@example.com"
    last = None
    for _ in range(ratelimit.MAX_FAILURES + 1):
        last = sign_in(client, email=email, password="nope-nope")
    assert last is not None
    assert last.status_code == 429
    assert "Too many sign-in attempts" in last.text
    assert last.headers["retry-after"] == str(ratelimit.WINDOW_SECONDS)
    # a different identifier from the same client is unaffected
    ok = sign_in(client)
    assert ok.status_code == 303
    ratelimit.reset_all()


# --------------------------------------------------------------------------
# Materialization badges
# --------------------------------------------------------------------------


def test_catalog_and_detail_show_materialization_badges(client):
    sign_in(client)
    catalog = client.get("/models")
    assert catalog.status_code == 200
    for materialization in ("view", "table", "incremental"):
        assert f'title="Materialization">{materialization}<' in catalog.text

    model_id = model_id_by_name("fct_orders")
    detail = client.get(f"/models/{model_id}")
    assert 'title="Materialization">incremental<' in detail.text

    with get_conn() as conn:
        row = conn.execute(
            "SELECT materialization FROM models WHERE id = ?", (model_id,)
        ).fetchone()
    assert row["materialization"] == "incremental"


def test_created_model_defaults_to_a_view_materialization(client):
    sign_in(client)
    response = create_model(client, name="mat_default_check")
    assert response.status_code == 303
    detail = client.get(response.headers["location"].split("?")[0])
    assert 'title="Materialization">view<' in detail.text
