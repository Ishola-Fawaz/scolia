"""Imports every module that defines background tasks, so the worker knows them all."""

from app.modules.auth import service as auth_service  # noqa: F401  (auth.* emails)
