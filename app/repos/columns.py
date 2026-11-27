"""Column queries and the id-preserving diff/upsert used when saving a model."""

DATA_TYPES = (
    "text",
    "integer",
    "numeric",
    "boolean",
    "timestamp",
    "date",
    "json",
)


def latest_status_by_column(conn, model_id: int) -> dict[int, str]:
    """Status of the most recent test per column (ties broken by the newest row)."""
    rows = conn.execute(
        """
        SELECT column_id, status FROM test_results
        WHERE model_id = ? AND column_id IS NOT NULL
        ORDER BY column_id, executed_at DESC, id DESC
        """,
        (model_id,),
    ).fetchall()
    statuses: dict[int, str] = {}
    for row in rows:
        # Rows arrive newest-first per column, so the first status wins.
        if row["column_id"] not in statuses:
            statuses[row["column_id"]] = row["status"]
    return statuses


def list_columns(conn, model_id: int) -> list[dict]:
    statuses = latest_status_by_column(conn, model_id)
    rows = conn.execute(
        "SELECT id, name, data_type, description, ordinal FROM columns"
        " WHERE model_id = ? ORDER BY ordinal, id",
        (model_id,),
    ).fetchall()
    columns = []
    for row in rows:
        column = dict(row)
        column["status"] = statuses.get(row["id"])
        columns.append(column)
    return columns


def sync_columns(conn, model_id: int, rows: list[dict]) -> None:
    """Update, insert and delete columns so submitted rows keep their ids.

    Rows carrying an id that belongs to this model are UPDATEd in place, which
    preserves the test results that drive the per-column status dot. Removed
    rows have their test results deleted first, inside the same transaction.
    """
    existing_ids = {
        row["id"]
        for row in conn.execute(
            "SELECT id FROM columns WHERE model_id = ?", (model_id,)
        ).fetchall()
    }
    submitted_ids = {row["id"] for row in rows if row.get("id") in existing_ids}

    for removed_id in existing_ids - submitted_ids:
        conn.execute("DELETE FROM test_results WHERE column_id = ?", (removed_id,))
        conn.execute(
            "DELETE FROM columns WHERE id = ? AND model_id = ?", (removed_id, model_id)
        )

    for ordinal, row in enumerate(rows):
        column_id = row.get("id")
        if column_id in existing_ids:
            conn.execute(
                "UPDATE columns SET name = ?, data_type = ?, description = ?, ordinal = ?"
                " WHERE id = ? AND model_id = ?",
                (
                    row["name"],
                    row["data_type"],
                    row["description"],
                    ordinal,
                    column_id,
                    model_id,
                ),
            )
        else:
            conn.execute(
                "INSERT INTO columns (model_id, name, data_type, description, ordinal)"
                " VALUES (?, ?, ?, ?, ?)",
                (model_id, row["name"], row["data_type"], row["description"], ordinal),
            )
