"""Direct lineage edges in both directions for a model."""


def upstream_models(conn, model_id: int) -> list[dict]:
    """Edges whose downstream end is this model (i.e. things this model reads from)."""
    rows = conn.execute(
        """
        SELECT le.id AS edge_id, m.id AS model_id, m.name AS model_name,
               m.schema_name, c.name AS target_column
        FROM lineage_edges le
        JOIN models m ON m.id = le.upstream_model_id
        LEFT JOIN columns c ON c.id = le.target_column_id
        WHERE le.downstream_model_id = ?
        ORDER BY m.name COLLATE NOCASE
        """,
        (model_id,),
    ).fetchall()
    return [dict(row) for row in rows]


def downstream_models(conn, model_id: int) -> list[dict]:
    """Edges whose upstream end is this model (i.e. things that read from this model)."""
    rows = conn.execute(
        """
        SELECT le.id AS edge_id, m.id AS model_id, m.name AS model_name,
               m.schema_name, c.name AS target_column
        FROM lineage_edges le
        JOIN models m ON m.id = le.downstream_model_id
        LEFT JOIN columns c ON c.id = le.target_column_id
        WHERE le.upstream_model_id = ?
        ORDER BY m.name COLLATE NOCASE
        """,
        (model_id,),
    ).fetchall()
    return [dict(row) for row in rows]
