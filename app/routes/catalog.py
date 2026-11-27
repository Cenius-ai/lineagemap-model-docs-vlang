"""The catalog list with server-side search, plus model creation."""

from starlette.responses import RedirectResponse

from .. import forms, guard, views
from ..db import get_conn
from ..repos import columns as columns_repo
from ..repos import models as models_repo

MAX_QUERY_LENGTH = 120


@guard.protected
async def index(request):
    query = (request.query_params.get("q") or "").strip()[:MAX_QUERY_LENGTH]
    with get_conn() as conn:
        total_models = models_repo.catalog_stats(conn)["models"]
        if query:
            results = models_repo.search_models(conn, query)
        else:
            results = models_repo.list_models(conn)
    return views.render(
        request,
        "catalog.html",
        query=query,
        models=results,
        total_models=total_models,
        page_title="Catalog",
    )


@guard.protected
async def new_form(request):
    return views.render(
        request,
        "model_edit.html",
        mode="create",
        form_action="/models",
        model={"name": "", "schema_name": "marts", "description": ""},
        columns=[{"id": None, "name": "", "data_type": "text", "description": ""}],
        errors={},
        page_title="New model",
    )


@guard.protected
async def create(request):
    form = await request.form()
    payload, errors = forms.parse_model_form(form)
    if not guard.verify_csrf(request, form.get("csrf_token")):
        errors.setdefault("form", "Your form expired. Please review and save again.")

    model_id = None
    if not errors:
        with get_conn() as conn:
            if models_repo.get_model_by_name(conn, payload["name"]):
                errors["name"] = "That model name is already taken."
            else:
                model_id = models_repo.create_model(
                    conn,
                    payload["name"],
                    payload["schema_name"],
                    payload["description"],
                )
                columns_repo.sync_columns(conn, model_id, payload["columns"])

    if errors:
        return views.render(
            request,
            "model_edit.html",
            mode="create",
            form_action="/models",
            model={
                "name": payload["name"],
                "schema_name": payload["schema_name"],
                "description": payload["description"],
            },
            columns=payload["columns"] or [
                {"id": None, "name": "", "data_type": "text", "description": ""}
            ],
            errors=errors,
            page_title="New model",
        )

    return RedirectResponse(f"/models/{model_id}?msg=saved", status_code=303)
