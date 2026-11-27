-- Lineagemap Model Docs schema. Applied idempotently at boot.
-- Foreign keys are enabled per connection in app/db.py.

CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY,
    email         TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    created_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sessions (
    id         TEXT PRIMARY KEY,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    csrf_token TEXT NOT NULL,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_sessions_user ON sessions(user_id);

CREATE TABLE IF NOT EXISTS models (
    id              INTEGER PRIMARY KEY,
    name            TEXT NOT NULL UNIQUE COLLATE NOCASE,
    description     TEXT NOT NULL DEFAULT '',
    schema_name     TEXT NOT NULL DEFAULT 'analytics',
    materialization TEXT NOT NULL DEFAULT 'view'
                    CHECK (materialization IN ('view', 'table', 'incremental', 'ephemeral')),
    created_at      TEXT NOT NULL,
    updated_at      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS columns (
    id          INTEGER PRIMARY KEY,
    model_id    INTEGER NOT NULL REFERENCES models(id) ON DELETE CASCADE,
    name        TEXT NOT NULL,
    data_type   TEXT NOT NULL DEFAULT 'text',
    description TEXT NOT NULL DEFAULT '',
    ordinal     INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS ix_columns_model ON columns(model_id);

CREATE TABLE IF NOT EXISTS lineage_edges (
    id                 INTEGER PRIMARY KEY,
    upstream_model_id  INTEGER NOT NULL REFERENCES models(id) ON DELETE CASCADE,
    downstream_model_id INTEGER NOT NULL REFERENCES models(id) ON DELETE CASCADE,
    target_column_id   INTEGER REFERENCES columns(id) ON DELETE SET NULL,
    created_at         TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_lineage_upstream ON lineage_edges(upstream_model_id);
CREATE INDEX IF NOT EXISTS ix_lineage_downstream ON lineage_edges(downstream_model_id);

CREATE TABLE IF NOT EXISTS test_results (
    id          INTEGER PRIMARY KEY,
    model_id    INTEGER NOT NULL REFERENCES models(id) ON DELETE CASCADE,
    column_id   INTEGER REFERENCES columns(id) ON DELETE CASCADE,
    test_name   TEXT NOT NULL,
    status      TEXT NOT NULL CHECK (status IN ('pass', 'warn', 'fail')),
    message     TEXT NOT NULL DEFAULT '',
    executed_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_tests_model ON test_results(model_id);
CREATE INDEX IF NOT EXISTS ix_tests_column ON test_results(column_id);
