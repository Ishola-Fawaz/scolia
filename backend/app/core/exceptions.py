"""One error shape for the whole API: {"error": {"code", "message", "fields"}}."""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError
from starlette.exceptions import HTTPException

logger = logging.getLogger("scolia")


class AppError(Exception):
    """Raise from services for expected failures, such as not found or not allowed."""

    def __init__(
        self, status_code: int, code: str, message: str, fields: dict[str, str] | None = None
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.fields = fields or {}


def error_response(
    status_code: int,
    code: str,
    message: str,
    fields: dict[str, str] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    body = {"error": {"code": code, "message": message, "fields": fields or {}}}
    return JSONResponse(body, status_code=status_code, headers=headers)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
        return error_response(exc.status_code, exc.code, exc.message, exc.fields)

    @app.exception_handler(HTTPException)
    async def handle_http_error(_: Request, exc: HTTPException) -> JSONResponse:
        return error_response(
            exc.status_code, "http_error", str(exc.detail), headers=dict(exc.headers or {})
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        # Only the location and message are returned, never the submitted value.
        fields = {
            ".".join(str(part) for part in e["loc"][1:]): e["msg"].removeprefix("Value error, ")
            for e in exc.errors()
        }
        return error_response(
            422, "validation_error", "Check the highlighted fields and try again.", fields
        )

    @app.exception_handler(OperationalError)
    async def handle_database_down(_: Request, exc: OperationalError) -> JSONResponse:
        # A database that is asleep (Neon's free tier) or restarting: worth retrying.
        logger.warning(
            "database unavailable", extra={"context": {"error": type(exc.orig).__name__}}
        )
        return error_response(
            503,
            "database_unavailable",
            "Scolia can't reach its database right now. Try again in a moment.",
            headers={"Retry-After": "5"},
        )

    @app.exception_handler(Exception)
    async def handle_unexpected(_: Request, exc: Exception) -> JSONResponse:
        # The traceback is still logged by the server; the visitor gets the usual shape.
        return error_response(500, "internal_error", "Something went wrong on our side.")
