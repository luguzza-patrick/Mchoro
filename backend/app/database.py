"""Database engine and session configuration.

The connection is configured with the ``REPORTIFY_DATABASE_URL`` environment
variable, which accepts any SQLAlchemy database URL. The default is a local
SQLite file, but switching databases requires no code changes, for example:

    REPORTIFY_DATABASE_URL=postgresql://user:secret@localhost:5432/reportify

Plain ``postgres://`` and ``postgresql://`` URLs are rewritten to use the
bundled ``psycopg`` driver, so the value can be copied from a hosting provider
or a ``docker run`` command without adding ``+psycopg``.
"""

from __future__ import annotations

import os
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import StaticPool

DEFAULT_DATABASE_URL = "sqlite:///./reportify.db"
_POSTGRES_PREFIXES = ("postgres://", "postgresql://")


def normalize_database_url(url: str) -> str:
    """Point plain PostgreSQL URLs at the installed ``psycopg`` driver.

    SQLAlchemy otherwise infers ``psycopg2`` from a ``postgresql://`` URL,
    which is not a dependency here. Accepting the standard spelling keeps the
    configuration identical to what Docker and hosted databases advertise.
    """

    trimmed = url.strip()
    for prefix in _POSTGRES_PREFIXES:
        if trimmed.startswith(prefix):
            return f"postgresql+psycopg://{trimmed.removeprefix(prefix)}"
    return trimmed


DATABASE_URL = normalize_database_url(
    os.getenv("REPORTIFY_DATABASE_URL", DEFAULT_DATABASE_URL)
)


class Base(DeclarativeBase):
    """Declarative base shared by every table."""


def create_db_engine(url: str) -> Engine:
    """Build an engine with the few dialect-specific options we need.

    Everything else is left to SQLAlchemy so that the store only relies on
    portable SQL. SQLite needs ``check_same_thread=False`` because FastAPI runs
    sync endpoints in a thread pool.
    """

    url = normalize_database_url(url)
    parsed = make_url(url)
    options: dict[str, object] = {}

    if parsed.get_backend_name() == "sqlite":
        options["connect_args"] = {"check_same_thread": False}
        if not parsed.database or parsed.database == ":memory:":
            # In-memory SQLite otherwise hands every connection its own empty
            # database. A static pool keeps one shared connection.
            options["poolclass"] = StaticPool
        else:
            # SQLite refuses to create a file inside a missing directory, which
            # makes a fresh Docker volume or a nested local path fail on first
            # start. Creating the parent here keeps "the DB is always there"
            # true for every configured location.
            db_path = Path(parsed.database).expanduser()
            if not db_path.is_absolute():
                db_path = Path.cwd() / db_path
            db_path.parent.mkdir(parents=True, exist_ok=True)
    else:
        # Server databases can drop connections while the app is idle (a
        # restarted container, a network blip, or a managed DB failover).
        # Pre-ping replaces dead connections instead of failing a request.
        options["pool_pre_ping"] = True

    return create_engine(url, **options)


engine = create_db_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

# A container database may still be starting when the app boots. Waiting a few
# seconds is friendlier than crashing the first request or the startup itself.
DB_CONNECT_ATTEMPTS = 10
DB_CONNECT_DELAY_SECONDS = 1.0


def wait_for_database() -> None:
    """Block until the database accepts a connection, or the retries run out."""

    for attempt in range(1, DB_CONNECT_ATTEMPTS + 1):
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
            return
        except OperationalError:
            if attempt == DB_CONNECT_ATTEMPTS:
                raise
            time.sleep(DB_CONNECT_DELAY_SECONDS)


def init_db() -> None:
    """Create any missing tables. Safe to call on every startup."""

    # Imported for its side effect: registering the table metadata.
    from . import db_models  # noqa: F401

    if engine.dialect.name != "sqlite":
        wait_for_database()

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
