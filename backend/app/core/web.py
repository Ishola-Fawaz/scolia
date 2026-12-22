"""Serving the built web app from the API, and headers for every response.

On Render the API and the app run as one service: one address, one cold start, and
no extra network hop between them. Docker Compose and local development still serve
the app separately (nginx and Vite).
"""

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import Settings

IMMUTABLE = "public, max-age=31536000, immutable"  # Vite file names change with content


class SecurityHeaders(BaseHTTPMiddleware):
    def __init__(self, app, *, hsts: bool, noindex: bool) -> None:
        super().__init__(app)
        self.hsts = hsts
        self.noindex = noindex

    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        headers = response.headers
        headers.setdefault("X-Content-Type-Options", "nosniff")
        headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        headers.setdefault("X-Frame-Options", "DENY")
        if self.hsts:
            headers.setdefault("Strict-Transport-Security", "max-age=31536000")
        if self.noindex:  # keep staging out of search results
            headers.setdefault("X-Robots-Tag", "noindex, nofollow")
        return response


def mount_web_app(app: FastAPI, settings: Settings, api_prefix: str) -> None:
    if not settings.web_dist:
        return
    root = Path(settings.web_dist).resolve()
    index = root / "index.html"
    if not index.is_file():
        raise RuntimeError(f"WEB_DIST is set but {index} doesn't exist. Build the frontend first.")

    # HEAD too: uptime monitors and link checkers use it, and FastAPI doesn't add it.
    @app.api_route("/{path:path}", methods=["GET", "HEAD"], include_in_schema=False)
    def web_app(path: str):
        if path == api_prefix.strip("/") or path.startswith(api_prefix.strip("/") + "/"):
            return JSONResponse(
                {"error": {"code": "not_found", "message": "Not found.", "fields": {}}},
                status_code=404,
            )
        if path:
            candidate = (root / path).resolve()
            # Only files inside the build folder; everything else is a page of the app.
            if candidate.is_file() and candidate.is_relative_to(root):
                cache = IMMUTABLE if path.startswith("assets/") else "public, max-age=3600"
                return FileResponse(candidate, headers={"Cache-Control": cache})
        return FileResponse(index, headers={"Cache-Control": "no-cache"})
