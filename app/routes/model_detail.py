"""Model detail: columns, per-column test status, test results and lineage."""

from .. import guard, views
from ..repos import models as models_repo
from ..db import get_conn
from ..repos import columns as columns_repo
from ..repos import lineage as lineage_repo
from ..repos import tests as tests_repo


def load_detail(conn, model_id: int) -> dict | None:
    model = models_repo.get_model(conn, model_id)
    if model is None:
        return None
    return {
        "model": model,
        "columns": columns_repo.list_columns(conn, model_id),
        "tests": tests_repo.list_tests(conn, model_id),
        "counts": tests_repo.status_counts(conn, model_id),
        "upstream": lineage_repo.upstream_models(conn, model_id),
        "downstream": lineage_repo.downstream_models(conn, model_id),
    }


@guard.protected
async def detail(request):
    model_id = request.path_params["model_id"]
    with get_conn() as conn:
        data = load_detail(conn, model_id)
    if data is None:
        return views.not_found(
            request, "No model with that id exists in this catalog."
        )
    return views.render(
        request,
        "model_detail.html",
        page_title=data["model"]["name"],
        **data,
    )
