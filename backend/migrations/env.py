"""Alembic environment. The database URL comes from app settings, never from alembic.ini."""

from alembic import context
from sqlalchemy import create_engine, pool, text

import app.models  # noqa: F401  (registers every table)
from app.core.config import get_settings
from app.core.database import Base

target_metadata = Base.metadata


def run_offline() -> None:
    context.configure(
        url=get_settings().database_url, target_metadata=target_metadata, literal_binds=True
    )
    with context.begin_transaction():
        context.run_migrations()


def run_online() -> None:
    engine = create_engine(get_settings().database_url, poolclass=pool.NullPool)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            # If two containers start at once, the second waits instead of racing.
            connection.execute(text("SELECT pg_advisory_xact_lock(7140021)"))
            context.run_migrations()


if context.is_offline_mode():
    run_offline()
else:
    run_online()
