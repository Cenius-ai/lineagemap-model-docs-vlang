"""Idempotent seeding: the demo accounts and the warehouse catalog.

Runs on the normal boot path (and via `python -m app.seed`). It never starts
the HTTP server and it never duplicates rows: every insert is guarded by a
check-before-insert.
"""

import sys
from datetime import datetime, timedelta, timezone

from . import auth
from .data.seed_models import SEED_EDGES, SEED_MODELS, SEED_USERS
from .db import get_conn, init_db


def _iso(hours_ago: float) -> str:
    moment = datetime.now(timezone.utc) - timedelta(hours=hours_ago)
    return moment.replace(microsecond=0).isoformat()


def seed_users(conn) -> int:
    """Create the demo accounts if they are missing. Passwords are hashed here."""
    inserted = 0
    for email, password, created_hours_ago in SEED_USERS:
        existing = conn.execute(
            "SELECT 1 FROM users WHERE email = ?", (email,)
        ).fetchone()
        if existing:
            continue
        conn.execute(
            "INSERT INTO users (email, password_hash, created_at) VALUES (?, ?, ?)",
            (email, auth.hash_password(password), _iso(created_hours_ago)),
        )
        inserted += 1
    return inserted


def seed_catalog(conn) -> int:
    """Insert the seeded models, columns, test results and lineage edges once."""
    existing = conn.execute("SELECT COUNT(*) AS n FROM models").fetchone()["n"]
    if existing:
        return 0

    model_ids: dict[str, int] = {}
    column_ids: dict[tuple[str, str], int] = {}

    for spec in SEED_MODELS:
        updated_hours_ago = spec["updated_hours_ago"]
        cursor = conn.execute(
            "INSERT INTO models"
            " (name, description, schema_name, materialization, created_at, updated_at)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (
                spec["name"],
                spec["description"],
                spec["schema_name"],
                spec["materialization"],
                _iso(updated_hours_ago * 4 + 24),
                _iso(updated_hours_ago),
            ),
        )
        model_id = int(cursor.lastrowid)
        if not model_id:
            raise RuntimeError(f"seed: models insert returned no id for {spec['name']}")
        model_ids[spec["name"]] = model_id

        for ordinal, (name, data_type, description) in enumerate(spec["columns"]):
            column_cursor = conn.execute(
                "INSERT INTO columns (model_id, name, data_type, description, ordinal)"
                " VALUES (?, ?, ?, ?, ?)",
                (model_id, name, data_type, description, ordinal),
            )
            column_id = int(column_cursor.lastrowid)
            if not column_id:
                raise RuntimeError(f"seed: columns insert returned no id for {name}")
            column_ids[(spec["name"], name)] = column_id

        for test_name, status, message, column_name, hours_ago in spec["tests"]:
            column_id = None
            if column_name is not None:
                column_id = column_ids.get((spec["name"], column_name))
                if column_id is None:
                    raise RuntimeError(
                        f"seed: test {test_name} references unknown column {column_name}"
                    )
            conn.execute(
                "INSERT INTO test_results"
                " (model_id, column_id, test_name, status, message, executed_at)"
                " VALUES (?, ?, ?, ?, ?, ?)",
                (model_id, column_id, test_name, status, message, _iso(hours_ago)),
            )

    for upstream, downstream, target_column in SEED_EDGES:
        upstream_id = model_ids.get(upstream)
        downstream_id = model_ids.get(downstream)
        if upstream_id is None or downstream_id is None:
            raise RuntimeError(f"seed: edge {upstream} -> {downstream} references an unknown model")
        target_id = None
        if target_column is not None:
            target_id = column_ids.get((downstream, target_column))
            if target_id is None:
                raise RuntimeError(
                    f"seed: edge {upstream} -> {downstream} targets unknown column {target_column}"
                )
        conn.execute(
            "INSERT INTO lineage_edges"
            " (upstream_model_id, downstream_model_id, target_column_id, created_at)"
            " VALUES (?, ?, ?, ?)",
            (upstream_id, downstream_id, target_id, _iso(48)),
        )

    return len(SEED_MODELS)


def seed_all() -> tuple[int, int]:
    """Create the schema when missing, then seed. Returns (users, models) inserted."""
    init_db()
    with get_conn() as conn:
        users = seed_users(conn)
        models = seed_catalog(conn)
    return users, models


def main() -> int:
    users, models = seed_all()
    print(f"Seed complete: {users} account(s) and {models} model(s) inserted.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
