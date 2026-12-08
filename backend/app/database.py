"""Database engine and session configuration.

The connection is configured with the ``REPORTIFY_DATABASE_URL`` environment
variable, which accepts any SQLAlchemy database URL. The default is a local
SQLite file, but switching databases requires no code changes, for example:

    REPORTIFY_DATABASE_URL=postgresql+psycopg://user:secret@localhost/reportify

A driver for the target database (such as ``psycopg``) must be installed first.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import StaticPool

DEFAULT_DATABASE_URL = "sqlite:///./reportify.db"
DATABASE_URL = os.getenv("REPORTIFY_DATABASE_URL", DEFAULT_DATABASE_URL)


class Base(DeclarativeBase):
    """Declarative base shared by every table."""


def create_db_engine(url: str) -> Engine:
    """Build an engine with the few dialect-specific options we need.

    Everything else is left to SQLAlchemy so that the store only relies on
    portable SQL. SQLite needs ``check_same_thread=False`` because FastAPI runs
    sync endpoints in a thread pool.
    """

    parsed = make_url(url)
    options: dict[str, object] = {}

    if parsed.get_backend_name() == "sqlite":
        options["connect_args"] = {"check_same_thread": False}
        if not parsed.database or parsed.database == ":memory:":
            # In-memory SQLite otherwise hands every connection its own empty
            # database. A static pool keeps one shared connection.
            options["poolclass"] = StaticPool

    return create_engine(url, **options)


engine = create_db_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def init_db() -> None:
    """Create any missing tables. Safe to call on every startup."""

    # Imported for its side effect: registering the table metadata.
    from . import db_models  # noqa: F401

    Base.metadata.create_all(bind=engine)


@contextmanager
def session_scope() -> Iterator[Session]:
    """Provide a transactional session that commits on success and rolls back
    on failure. Each store operation owns its session, which keeps the store
    usable from FastAPI's thread pool without sharing connections across
    requests.
    """

    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
