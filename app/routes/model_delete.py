"""Delete a model behind a confirmation page, with full cascade cleanup."""

from starlette.responses import RedirectResponse

from .. import guard, views
from ..repos import models as models_repo
from ..db import get_conn

@guard.protected
async def confirm(request):
    model_id = request.path_params["model_id"]
    with get_conn() as conn:
        model = models_repo.get_model(conn, model_id)
        if model is None:
            return views.not_found(request, "No model with that id exists in this catalog.")
        impacts = models_repo.consequences(conn, model_id)
    return views.render(
        request,
        "model_delete_confirm.html",
        model=model,
        impacts=impacts,
        errors={},
        page_title=f"Delete {model['name']}",
    )


@guard.protected
async def delete(request):
    model_id = request.path_params["model_id"]
    form = await request.form()
    with get_conn() as conn:
        model = models_repo.get_model(conn, model_id)
        if model is None:
            return views.not_found(request, "No model with that id exists in this catalog.")
        if not guard.verify_csrf(request, form.get("csrf_token")):
            impacts = models_repo.consequences(conn, model_id)
            return views.render(
                request,
                "model_delete_confirm.html",
                model=model,
                impacts=impacts,
                errors={"form": "Your form expired. Please confirm the delete again."},
                page_title=f"Delete {model['name']}",
            )
        models_repo.delete_model(conn, model_id)
    return RedirectResponse("/models?msg=deleted", status_code=303)
