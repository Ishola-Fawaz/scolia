from datetime import UTC, datetime

from fastapi import APIRouter, Response
from fastapi.responses import JSONResponse

from app.core.rate_limit import limit
from app.modules.accounts import service
from app.modules.accounts.schemas import DeletionIn, DeletionOut
from app.modules.auth.dependencies import SESSION_COOKIE, CurrentUser, Db

router = APIRouter(tags=["accounts"])


@router.get("/account/export")
def export(user: CurrentUser, db: Db) -> JSONResponse:
    """A download of everything Scolia holds about the signed-in person."""
    limit(f"export:{user.id}", 10, 3600)
    name = user.profile.username if user.profile else "account"
    day = datetime.now(UTC).date().isoformat()
    return JSONResponse(
        service.export(db, user),
        headers={
            "Content-Disposition": f'attachment; filename="scolia-{name}-{day}.json"',
            "Cache-Control": "no-store",
        },
    )


@router.post("/account/deletion")
def delete_account(data: DeletionIn, user: CurrentUser, response: Response, db: Db) -> DeletionOut:
    """Closes the account now and erases it in 30 days, unless its owner signs in again."""
    limit(f"deletion:{user.id}", 10, 3600)
    erase_on = service.close(db, user, data.password)
    response.delete_cookie(SESSION_COOKIE, path="/")
    return DeletionOut(erase_on=erase_on)
