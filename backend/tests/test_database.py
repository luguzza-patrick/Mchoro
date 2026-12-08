"""Database engine configuration tests."""

from __future__ import annotations

from pathlib import Path

from sqlalchemy.pool import StaticPool

from app.database import create_db_engine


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
