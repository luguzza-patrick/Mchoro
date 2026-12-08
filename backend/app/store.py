"""Database-backed persistence for users and projects.

The store exposes the same domain-level API the routers used before, but every
operation now runs in its own SQLAlchemy session. Queries and writes use
portable SQLAlchemy constructs so the same code works with SQLite and future
PostgreSQL support.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .database import session_scope
from .db_models import ProjectRow, UserRow
from .models import DiagramDocument, Project, User


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(frozen=True)
class UserRecord:
    id: str
    email: str
    name: str
    password_hash: str
    created_at: datetime

    def public(self) -> User:
        return User(id=self.id, email=self.email, name=self.name, createdAt=self.created_at)


class RevisionConflict(Exception):
    """The submitted revision is not newer than the stored revision."""


class DatabaseStore:
    """All state lives in the configured database."""

    def clear(self) -> None:
        """Remove every row. Used by tests and local resets."""

        with session_scope() as session:
            # Deleting projects first keeps the operation valid on databases
            # that enforce the owner foreign key.
            session.execute(delete(ProjectRow))
            session.execute(delete(UserRow))

    # ------------------------------------------------------------------ users

    def create_user(
        self,
        *,
        email: str,
        name: str,
        password_hash: str,
        user_id: str | None = None,
        created_at: datetime | None = None,
    ) -> User:
        normalized = email.strip().lower()
        row = UserRow(
            id=user_id or str(uuid4()),
            email=normalized,
            name=name.strip() or normalized.split("@")[0],
            password_hash=password_hash,
            created_at=created_at or utcnow(),
        )

        with session_scope() as session:
            if session.scalar(select(UserRow.id).where(UserRow.email == normalized)) is not None:
                raise ValueError("An account with that email already exists.")
            session.add(row)
            try:
                session.flush()
            except IntegrityError as exc:
                # The unique email constraint also covers concurrent inserts.
                raise ValueError("An account with that email already exists.") from exc
            return _user(row)

    def find_user_by_email(self, email: str) -> UserRecord | None:
        normalized = email.strip().lower()
        with session_scope() as session:
            row = session.scalar(select(UserRow).where(UserRow.email == normalized))
            return _user_record(row) if row is not None else None

    def get_user(self, user_id: str) -> User | None:
        with session_scope() as session:
            row = session.get(UserRow, user_id)
            return _user(row) if row is not None else None

    # --------------------------------------------------------------- projects

    def list_projects(self, user_id: str) -> list[Project]:
        with session_scope() as session:
            rows = session.scalars(
                select(ProjectRow)
                .where(ProjectRow.owner_id == user_id)
                .order_by(ProjectRow.sort_order.asc(), ProjectRow.id.asc())
            ).all()
            return [_project(row) for row in rows]

    def get_project(self, user_id: str, project_id: str) -> Project | None:
        with session_scope() as session:
            row = _owned_row(session, user_id, project_id)
            return _project(row) if row is not None else None

    def create_project(
        self,
        user_id: str,
        *,
        name: str,
        document: DiagramDocument,
        description: str = "",
    ) -> Project:
        with session_scope() as session:
            row = ProjectRow(
                id=str(uuid4()),
                owner_id=user_id,
                name=name.strip() or "Untitled diagram",
                description=description,
                updated_at=utcnow(),
                revision=0,
                document=document.model_dump(mode="json"),
                sort_order=_front_order(session, user_id),
            )
            session.add(row)
            session.flush()
            return _project(row)

    def rename_project(self, user_id: str, project_id: str, name: str) -> Project | None:
        with session_scope() as session:
            row = _owned_row(session, user_id, project_id)
            if row is None:
                return None
            trimmed = name.strip()
            if trimmed:
                row.name = trimmed
            row.updated_at = utcnow()
            session.flush()
            return _project(row)

    def delete_project(self, user_id: str, project_id: str) -> bool:
        with session_scope() as session:
            result = session.execute(
                delete(ProjectRow).where(
                    ProjectRow.id == project_id,
                    ProjectRow.owner_id == user_id,
                )
            )
            return result.rowcount > 0

    def duplicate_project(self, user_id: str, project_id: str) -> Project | None:
        with session_scope() as session:
            source = _owned_row(session, user_id, project_id)
            if source is None:
                return None

            copy = ProjectRow(
                id=str(uuid4()),
                owner_id=user_id,
                name=f"{source.name} (copy)",
                description="",
                updated_at=utcnow(),
                revision=0,
                # Validating and re-dumping guarantees an independent copy of
                # the JSON structure rather than a shared reference.
                document=DiagramDocument.model_validate(source.document).model_dump(mode="json"),
                sort_order=_front_order(session, user_id),
            )
            session.add(copy)
            session.flush()
            return _project(copy)

    def save_document(
        self,
        user_id: str,
        project_id: str,
        *,
        document: DiagramDocument,
        revision: int,
    ) -> Project | None:
        with session_scope() as session:
            # A single conditional UPDATE makes the optimistic concurrency check
            # atomic across processes, not just within one Python process.
            result = session.execute(
                update(ProjectRow)
                .where(
                    ProjectRow.id == project_id,
                    ProjectRow.owner_id == user_id,
                    ProjectRow.revision < revision,
                )
                .values(
                    document=document.model_dump(mode="json"),
                    revision=revision,
                    updated_at=utcnow(),
                )
                .execution_options(synchronize_session=False)
            )

            if result.rowcount == 0:
                stored_revision = session.scalar(
                    select(ProjectRow.revision).where(
                        ProjectRow.id == project_id,
                        ProjectRow.owner_id == user_id,
                    )
                )
                if stored_revision is None:
                    return None
                raise RevisionConflict("A newer revision already exists.")

            row = session.scalar(
                select(ProjectRow).where(
                    ProjectRow.id == project_id,
                    ProjectRow.owner_id == user_id,
                )
            )
            return _project(row)

    # ------------------------------------------------------------------ seeds

    def insert_seed_project(self, user_id: str, project: Project) -> None:
        with session_scope() as session:
            last_order = session.scalar(
                select(func.coalesce(func.max(ProjectRow.sort_order), -1)).where(
                    ProjectRow.owner_id == user_id
                )
            )
            session.add(
                ProjectRow(
                    id=project.id,
                    owner_id=user_id,
                    name=project.name,
                    description=project.description,
                    updated_at=project.updatedAt,
                    revision=project.revision,
                    document=project.document.model_dump(mode="json"),
                    sort_order=int(last_order) + 1,
                )
            )


# ---------------------------------------------------------------- conversions


def _user(row: UserRow) -> User:
    return User(
        id=row.id,
        email=row.email,
        name=row.name,
        createdAt=row.created_at,
    )


def _user_record(row: UserRow) -> UserRecord:
    return UserRecord(
        id=row.id,
        email=row.email,
        name=row.name,
        password_hash=row.password_hash,
        created_at=row.created_at,
    )


def _project(row: ProjectRow) -> Project:
    return Project(
        id=row.id,
        name=row.name,
        description=row.description,
        updatedAt=row.updated_at,
        revision=row.revision,
        document=DiagramDocument.model_validate(row.document),
    )


# ------------------------------------------------------------------- helpers


def _owned_row(session: Session, user_id: str, project_id: str) -> ProjectRow | None:
    return session.scalar(
        select(ProjectRow).where(
            ProjectRow.id == project_id,
            ProjectRow.owner_id == user_id,
        )
    )


def _front_order(session: Session, user_id: str) -> int:
    """Return a sort key that puts a new project ahead of existing ones."""

    earliest: Any = session.scalar(
        select(func.min(ProjectRow.sort_order)).where(ProjectRow.owner_id == user_id)
    )
    return 0 if earliest is None else int(earliest) - 1


store = DatabaseStore()
