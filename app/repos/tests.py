"""Test-result queries for a model."""


def list_tests(conn, model_id: int) -> list[dict]:
    rows = conn.execute(
        """
        SELECT t.id, t.test_name, t.status, t.message, t.executed_at,
               c.name AS column_name
        FROM test_results t
        LEFT JOIN columns c ON c.id = t.column_id
        WHERE t.model_id = ?
        ORDER BY
            CASE t.status WHEN 'fail' THEN 0 WHEN 'warn' THEN 1 ELSE 2 END,
            t.executed_at DESC,
            t.id DESC
        """,
        (model_id,),
    ).fetchall()
    return [dict(row) for row in rows]


def status_counts(conn, model_id: int) -> dict:
    counts = {"pass": 0, "warn": 0, "fail": 0}
    rows = conn.execute(
        "SELECT status, COUNT(*) AS n FROM test_results WHERE model_id = ? GROUP BY status",
        (model_id,),
    ).fetchall()
    for row in rows:
        counts[row["status"]] = row["n"]
    return counts
