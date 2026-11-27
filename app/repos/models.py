"""Queries for warehouse models, the catalog list and the server-side search.

Every statement is parameterized; the only interpolated text is `MODEL_FIELDS`,
a module-level constant with no user input in it.
"""

from ..db import utc_now_iso

MATERIALIZATIONS = ("view", "table", "incremental", "ephemeral")

MODEL_FIELDS = (
    "m.id, m.name, m.description, m.schema_name, m.materialization,"
    " m.created_at, m.updated_at"
)
LIKE_ESCAPE = "\\"


def like_pattern(query: str) -> str:
    """Wrap a term in wildcards, escaping LIKE metacharacters so they match literally."""
    escaped = (
        query.replace(LIKE_ESCAPE, LIKE_ESCAPE * 2)
        .replace("%", LIKE_ESCAPE + "%")
        .replace("_", LIKE_ESCAPE + "_")
    )
    return f"%{escaped}%"


def list_models(conn) -> list[dict]:
    rows = conn.execute(
        f"""
        SELECT {MODEL_FIELDS},
               (SELECT COUNT(*) FROM columns c WHERE c.model_id = m.id) AS column_count
        FROM models m
        ORDER BY m.name COLLATE NOCASE
        """
    ).fetchall()
    return [dict(row) for row in rows]


def search_models(conn, query: str) -> list[dict]:
    """Models matching the query on their own fields or on a column, plus the matched columns.

    The LEFT-side EXISTS keeps models that match only on their name/description,
    while the second query collects the column names to show underneath.
    """
    pattern = like_pattern(query)
    models = conn.execute(
        f"""
        SELECT {MODEL_FIELDS},
               (SELECT COUNT(*) FROM columns c WHERE c.model_id = m.id) AS column_count
        FROM models m
        WHERE m.name LIKE ? ESCAPE '{LIKE_ESCAPE}'
           OR m.description LIKE ? ESCAPE '{LIKE_ESCAPE}'
           OR EXISTS (
                SELECT 1 FROM columns c
                WHERE c.model_id = m.id
                  AND (c.name LIKE ? ESCAPE '{LIKE_ESCAPE}'
                       OR c.description LIKE ? ESCAPE '{LIKE_ESCAPE}')
           )
        ORDER BY m.name COLLATE NOCASE
        """,
        (pattern, pattern, pattern, pattern),
    ).fetchall()

    matched = conn.execute(
        f"""
        SELECT c.model_id, c.name FROM columns c
        WHERE c.name LIKE ? ESCAPE '{LIKE_ESCAPE}'
           OR c.description LIKE ? ESCAPE '{LIKE_ESCAPE}'
        ORDER BY c.ordinal
        """,
        (pattern, pattern),
    ).fetchall()

    by_model: dict[int, list[str]] = {}
    for row in matched:
        by_model.setdefault(row["model_id"], []).append(row["name"])

    results = []
    for row in models:
        item = dict(row)
        item["matched_columns"] = by_model.get(row["id"], [])
        results.append(item)
    return results


def get_model(conn, model_id: int) -> dict | None:
    row = conn.execute(
        f"SELECT {MODEL_FIELDS} FROM models m WHERE m.id = ?", (model_id,)
    ).fetchone()
    return dict(row) if row else None


def get_model_by_name(conn, name: str) -> dict | None:
    row = conn.execute(
        f"SELECT {MODEL_FIELDS} FROM models m WHERE m.name = ?", (name,)
    ).fetchone()
    return dict(row) if row else None


def recent_models(conn, limit: int = 5) -> list[dict]:
    rows = conn.execute(
        f"""
        SELECT {MODEL_FIELDS},
               (SELECT COUNT(*) FROM columns c WHERE c.model_id = m.id) AS column_count
        FROM models m
        ORDER BY m.updated_at DESC, m.id DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()
    return [dict(row) for row in rows]


def catalog_stats(conn) -> dict:
    counts = conn.execute(
        """
        SELECT
            (SELECT COUNT(*) FROM models) AS models,
            (SELECT COUNT(*) FROM columns) AS columns,
            (SELECT COUNT(*) FROM test_results WHERE status = 'pass') AS passing,
            (SELECT COUNT(*) FROM test_results WHERE status = 'warn') AS warning,
            (SELECT COUNT(*) FROM test_results WHERE status = 'fail') AS failing
        """
    ).fetchone()
    return dict(counts)


def consequences(conn, model_id: int) -> dict:
    row = conn.execute(
        """
        SELECT
            (SELECT COUNT(*) FROM columns WHERE model_id = ?) AS columns,
            (SELECT COUNT(*) FROM test_results WHERE model_id = ?) AS tests,
            (SELECT COUNT(*) FROM lineage_edges WHERE upstream_model_id = ?) AS downstream_links,
            (SELECT COUNT(*) FROM lineage_edges WHERE downstream_model_id = ?) AS upstream_links
        """,
        (model_id, model_id, model_id, model_id),
    ).fetchone()
    return dict(row)


def create_model(
    conn, name: str, schema_name: str, description: str, materialization: str = "view"
) -> int:
    now = utc_now_iso()
    cursor = conn.execute(
        "INSERT INTO models"
        " (name, description, schema_name, materialization, created_at, updated_at)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (name, description, schema_name, materialization, now, now),
    )
    return int(cursor.lastrowid)


def update_model(conn, model_id: int, name: str, schema_name: str, description: str) -> None:
    conn.execute(
        "UPDATE models SET name = ?, schema_name = ?, description = ?, updated_at = ?"
        " WHERE id = ?",
        (name, schema_name, description, utc_now_iso(), model_id),
    )


def delete_model(conn, model_id: int) -> None:
    """Remove the model and everything that hangs off it, in one transaction."""
    conn.execute("DELETE FROM test_results WHERE model_id = ?", (model_id,))
    conn.execute("DELETE FROM columns WHERE model_id = ?", (model_id,))
    conn.execute(
        "DELETE FROM lineage_edges WHERE upstream_model_id = ? OR downstream_model_id = ?",
        (model_id, model_id),
    )
    conn.execute("DELETE FROM models WHERE id = ?", (model_id,))
