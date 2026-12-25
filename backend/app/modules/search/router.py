from typing import Annotated, Literal

from fastapi import APIRouter, Query, Request

from app.core.client_ip import client_ip
from app.core.rate_limit import limit
from app.modules.auth.dependencies import Db, OptionalSession
from app.modules.search import service
from app.modules.search.schemas import SearchOut

router = APIRouter(tags=["search"])


@router.get("/search")
def search(
    request: Request,
    db: Db,
    session: OptionalSession,
    q: Annotated[str, Query(min_length=1, max_length=100)],
    type: Literal["all", "posts", "questions", "people", "communities", "resources"] = "all",
    cursor: str | None = None,
) -> SearchOut:
    viewer = session.user if session else None
    who = str(viewer.id) if viewer else client_ip(request)
    limit(f"search:{who}", 120, 60)
    return service.search(db, viewer, q.strip(), type, cursor)
