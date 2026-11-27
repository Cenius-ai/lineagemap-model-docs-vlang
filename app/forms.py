"""Parsing and validation for the model create/edit form.

Validation happens here at the boundary: values are trimmed, allowlisted and
range-checked before any SQL runs. Errors are returned per field so the
template can render them beside the input that caused them.
"""

from .repos.columns import DATA_TYPES

MAX_NAME_LENGTH = 80
MAX_SCHEMA_LENGTH = 40
MAX_DESCRIPTION_LENGTH = 500


def _read_rows(form) -> list[dict]:
    """Pair the repeated column inputs by position."""
    ids = form.getlist("col_id")
    names = form.getlist("col_name")
    types = form.getlist("col_type")
    descriptions = form.getlist("col_description")
    rows = []
    for index in range(len(names)):
        rows.append(
            {
                "id": (ids[index] if index < len(ids) else "").strip(),
                "name": (names[index] or "").strip(),
                "data_type": (types[index] if index < len(types) else "text") or "text",
                "description": (descriptions[index] if index < len(descriptions) else "").strip(),
                "index": index,
            }
        )
    return rows


def parse_model_form(form) -> tuple[dict, dict]:
    """Return (payload, errors). `payload` holds the values to save or re-render."""
    name = (form.get("name") or "").strip()
    schema_name = (form.get("schema_name") or "").strip() or "analytics"
    description = (form.get("description") or "").strip()
    errors: dict[str, str] = {}

    if not name:
        errors["name"] = "Enter a model name."
    elif len(name) > MAX_NAME_LENGTH:
        errors["name"] = f"Use at most {MAX_NAME_LENGTH} characters."

    if len(schema_name) > MAX_SCHEMA_LENGTH:
        errors["schema_name"] = f"Use at most {MAX_SCHEMA_LENGTH} characters."

    if len(description) > MAX_DESCRIPTION_LENGTH:
        errors["description"] = f"Use at most {MAX_DESCRIPTION_LENGTH} characters."

    columns: list[dict] = []
    seen_names: set[str] = set()
    for row in _read_rows(form):
        # A completely blank row is an unused input, not an error.
        if not row["name"] and not row["description"]:
            continue
        index = row["index"]
        if not row["name"]:
            errors[f"column_{index}"] = "Enter a column name."
            continue
        if len(row["name"]) > MAX_NAME_LENGTH:
            errors[f"column_{index}"] = f"Use at most {MAX_NAME_LENGTH} characters."
            continue
        if row["name"] in seen_names:
            errors[f"column_{index}"] = "This column name is used twice."
            continue
        seen_names.add(row["name"])
        columns.append(
            {
                "id": int(row["id"]) if row["id"].isdigit() else None,
                "name": row["name"],
                "data_type": row["data_type"] if row["data_type"] in DATA_TYPES else "text",
                "description": row["description"],
            }
        )

    payload = {
        "name": name,
        "schema_name": schema_name,
        "description": description,
        "columns": columns,
    }
    return payload, errors
