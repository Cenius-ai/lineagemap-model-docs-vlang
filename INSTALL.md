# Install and run

## Prerequisites

- Python 3.11 or newer with `pip`.
- No database server, no Node.js, no build tools. SQLite ships with Python.

## 1. Install dependencies, create the schema, seed the demo data

```bash
sh install.sh
```

What it does, in order:

1. upgrades `pip`, `setuptools` and `wheel`,
2. installs `requirements.txt`,
3. creates the SQLite schema in `lineagemap.db` and seeds the demo accounts plus the
   warehouse catalog (`python -m app.seed`),
4. verifies that `app.main` imports.

The script installs only project-level Python packages and exits — it never starts the
web server. It is safe to run again; every insert is guarded by a check-before-insert.

## 2. Start the server

```bash
uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
```

Or, equivalently:

```bash
python -m app.main
```

Open <http://localhost:8000> — you will be redirected to the sign-in page.

## 3. Sign in

| Email | Password |
| --- | --- |
| cenius@cenius.ai | cenius |

The username `cenius` also works. The credentials are printed on the sign-in card.

## 4. Run the tests

```bash
python -m pytest tests/ -q
```

The tests use their own throwaway SQLite file (see `tests/conftest.py`); they do not
touch `lineagemap.db`.

## Configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| `SESSION_SECRET` | development fallback | signs the session cookie |
| `LINEAGEMAP_DB` | `./lineagemap.db` | SQLite file path |
| `PORT` | `8000` | port used by `python -m app.main` |
| `LOG_LEVEL` | `INFO` | log verbosity |

Copy `.env.example` to `.env` only if you want to override them. No `.env` file is
required.

## Resetting the demo data

```bash
rm -f lineagemap.db lineagemap.db-wal lineagemap.db-shm
python -m app.seed
```

The next boot recreates the schema and re-seeds the catalog.
