"""Database engine configuration tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy.pool import StaticPool

from app.database import create_db_engine, normalize_database_url


@pytest.mark.parametrize("prefix", ["postgres://", "postgresql://"])
def test_plain_postgres_urls_use_the_bundled_psycopg_driver(prefix: str) -> None:
    """The URL form advertised by Docker should work without ``+psycopg``."""

    url = f"{prefix}sdip:sdip@127.0.0.1:5432/sdip"
    assert (
        normalize_database_url(url)
        == "postgresql+psycopg://sdip:sdip@127.0.0.1:5432/sdip"
    )

    engine = create_db_engine(url)
    try:
        assert engine.dialect.name == "postgresql"
        assert engine.dialect.driver == "psycopg"
    finally:
        engine.dispose()


def test_explicit_database_driver_is_preserved() -> None:
    url = "postgresql+psycopg://sdip:sdip@127.0.0.1:5432/sdip"

    assert normalize_database_url(url) == url


def test_sqlite_urls_are_left_alone() -> None:
    assert normalize_database_url("  sqlite:///./reportify.db  ") == "sqlite:///./reportify.db"


def test_sqlite_file_parent_directory_is_created(tmp_path: Path) -> None:
    """A fresh volume or nested local path must not fail on first start."""

    db_path = tmp_path / "nested" / "deeper" / "app.db"
    assert not db_path.parent.exists()

    engine = create_db_engine(f"sqlite:///{db_path}")
    engine.dispose()

    assert db_path.parent.is_dir()
    # Building the engine only prepares the directory; the file appears later.
    assert not db_path.exists()


def test_in_memory_sqlite_uses_a_shared_static_pool() -> None:
    engine = create_db_engine("sqlite://")

    assert isinstance(engine.pool, StaticPool)
    engine.dispose()
