"""Imports every module that defines background tasks, so the worker knows them all."""

from app.modules.auth import service as auth_service  # noqa: F401  (auth.* emails)
from app.modules.copyright import service as copyright_service  # noqa: F401  (copyright.*)
from app.modules.files import service as files_service  # noqa: F401  (files.check, files.delete)
