"""The overview dashboard: catalog counts, recent models and quick search."""

from .. import guard, views
from ..repos import models as models_repo
from ..db import get_conn


@guard.protected
async def overview(request):
    with get_conn() as conn:
        stats = models_repo.catalog_stats(conn)
        recent = models_repo.recent_models(conn, limit=5)
    return views.render(
        request,
        "overview.html",
        stats=stats,
        recent=recent,
        page_title="Overview",
    )
