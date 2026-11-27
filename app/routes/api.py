"""JSON endpoints: liveness and the catalog search used by any API client."""

from starlette.responses import JSONResponse

from .. import guard
from ..repos import models as models_repo
from ..db import get_conn

MAX_QUERY_LENGTH = 200


async def health(request):
    return JSONResponse({"status": "ok", "product": "Lineagemap Model Docs"})


@guard.protected
async def search(request):
    query = (request.query_params.get("q") or "").strip()
    if len(query) > MAX_QUERY_LENGTH:
        return JSONResponse({"detail": "query is too long"}, status_code=400)
    if not query:
        return JSONResponse({"query": "", "count": 0, "results": []})
    with get_conn() as conn:
        results = models_repo.search_models(conn, query)
    return JSONResponse(
        {
            "query": query,
            "count": len(results),
            "results": [
                {
                    "id": row["id"],
                    "name": row["name"],
                    "schema": row["schema_name"],
                    "description": row["description"],
                    "matched_columns": row["matched_columns"],
                }
                for row in results
            ],
        }
    )
