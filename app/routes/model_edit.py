"""Create is handled by the catalog module; this module owns editing."""

from starlette.responses import RedirectResponse

from .. import forms, guard, views
from ..repos import models as models_repo
from ..db import get_conn
from ..repos import columns as columns_repo


def _render_form(request, model: dict, columns: list[dict], errors: dict, status_code=200):
    return views.render(
        request,
        "model_edit.html",
        status_code=status_code,
        mode="edit",
        form_action=f"/models/{model['id']}",
        model=model,
        columns=columns,
        errors=errors,
        page_title=f"Edit {model['name']}",
    )


@guard.protected
async def edit_form(request):
    model_id = request.path_params["model_id"]
    with get_conn() as conn:
        model = models_repo.get_model(conn, model_id)
        if model is None:
            return views.not_found(request, "No model with that id exists in this catalog.")
        columns = columns_repo.list_columns(conn, model_id)
    if not columns:
        columns = [{"id": None, "name": "", "data_type": "text", "description": ""}]
    return _render_form(request, model, columns, {})


@guard.protected
async def update(request):
    model_id = request.path_params["model_id"]
    with get_conn() as conn:
        model = models_repo.get_model(conn, model_id)
    if model is None:
        return views.not_found(request, "No model with that id exists in this catalog.")

    form = await request.form()
    payload, errors = forms.parse_model_form(form)
    if not guard.verify_csrf(request, form.get("csrf_token")):
        errors.setdefault("form", "Your form expired. Please review and save again.")

    if not errors:
        with get_conn() as conn:
            clash = models_repo.get_model_by_name(conn, payload["name"])
            if clash and clash["id"] != model_id:
                errors["name"] = "That model name is already taken."
            else:
                models_repo.update_model(
                    conn,
                    model_id,
                    payload["name"],
                    payload["schema_name"],
                    payload["description"],
                )
                columns_repo.sync_columns(conn, model_id, payload["columns"])

    if errors:
        submitted = payload["columns"] or [
            {"id": None, "name": "", "data_type": "text", "description": ""}
        ]
        return _render_form(
            request,
            {
                "id": model_id,
                "name": payload["name"],
                "schema_name": payload["schema_name"],
                "description": payload["description"],
            },
            submitted,
            errors,
            status_code=200,
        )

    return RedirectResponse(f"/models/{model_id}?msg=saved", status_code=303)
