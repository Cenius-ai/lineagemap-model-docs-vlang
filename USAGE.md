# Using Lineagemap Model Docs

A short walkthrough of everything the running app does. Start the server
(`uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"`) and sign in as
`cenius@cenius.ai` / `cenius`.

## Sign in and sign up

`/login` is a centred card with the demo credential printed on it and a button that
fills the form. Passwords can be revealed with the show/hide toggle. Every failed
sign-in returns the same message — "Email or password is incorrect." — so the form
cannot be used to discover which addresses have accounts.

`/signup` validates the address and requires at least 8 characters, and reports
"already registered" beside the email field instead of failing with an error page.
Signing up signs you straight in. Any signed-in account can read and edit the shared
catalog.

## Overview (`/`)

The landing page after sign-in: counts of models, columns, passing tests and failing
tests, the quick-search box, and the five most recently updated models. Typing
`revenue` and pressing Enter lands on `/models?q=revenue`. Submitting it empty opens
the full catalog. If the catalog were empty, the page would invite you to create the
first model.

## Catalog (`/models`)

Every model as a dense row with its schema, column count, description and update time.
Search runs on the server: `?q=` matches model names and descriptions as well as column
names and descriptions. Matched column names appear as chips under the model; a model
matched only by its own name or description appears with no chips. The query is echoed
in the search field, with a **clear search** link. No matches renders
`no models match "…"` and a way back.

## Model detail (`/models/{id}`)

- Header with the model name, schema tag, description and **edit** / **delete** actions.
- Test summary: passing, warning and failing counts.
- Column table: name, data type, description, and a status dot — green pass, amber warn,
  red fail, grey untested (always paired with the word, not colour alone).
- Test results: test name, the column it targets (or `model`), status, last run, detail.
- Upstream and downstream lineage: each entry links to the related model and names the
  target column of the edge when one is recorded. Roots say "No upstream models",
  leaves say "No downstream models".

## Create and edit (`/models/new`, `/models/{id}/edit`)

The form takes a name (`fct_orders` style), a schema and a description, plus repeatable
column rows (name, data type from a fixed list, description). **+ add column** clones a
row and **remove** takes one away; a completely blank row is ignored. Saving validates
on the server: an invalid name, a duplicate name or a duplicated column name comes back
beside the field with everything you typed preserved.

Editing keeps column identity: renaming a column preserves its id, so its existing test
results — and therefore its status dot — stay attached. Adding a column leaves it
untested (grey). Removing a column deletes its test results in the same transaction.

## Delete (`/models/{id}/delete`)

A confirmation page names the model and counts what will go with it: columns, test
results, and upstream and downstream lineage links. **delete model** removes all of it
in one transaction and returns to the catalog with "Model deleted."; **cancel** returns
to the detail page having changed nothing.

## JSON endpoints

- `GET /api/health` → `{"status": "ok", "product": "Lineagemap Model Docs"}`
- `GET /api/search?q=customer` → `{"query": ..., "count": ..., "results": [{id, name,
  schema, description, matched_columns}]}`; an unauthenticated request gets 401 JSON.

```bash
curl -c /tmp/cookies -b /tmp/cookies http://127.0.0.1:8000/login > /tmp/login.html
# (sign in through the form, then)
curl -b /tmp/cookies 'http://127.0.0.1:8000/api/search?q=customer'
```
