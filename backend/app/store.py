"""Thread-safe in-memory persistence for users and projects."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from threading import RLock
from uuid import uuid4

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


class InMemoryStore:
    """All state lives in this process. Reads and writes return deep copies."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._users: dict[str, UserRecord] = {}
        self._email_index: dict[str, str] = {}
        self._projects: dict[str, Project] = {}
        self._owners: dict[str, str] = {}
        self._orders: dict[str, list[str]] = {}

    def clear(self) -> None:
        with self._lock:
            self._users.clear()
            self._email_index.clear()
            self._projects.clear()
            self._owners.clear()
            self._orders.clear()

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
        with self._lock:
            if normalized in self._email_index:
                raise ValueError("An account with that email already exists.")
            record = UserRecord(
                id=user_id or str(uuid4()),
                email=normalized,
                name=name.strip() or normalized.split("@")[0],
                password_hash=password_hash,
                created_at=created_at or utcnow(),
            )
            self._users[record.id] = record
            self._email_index[record.email] = record.id
            self._orders.setdefault(record.id, [])
            return record.public()

    def find_user_by_email(self, email: str) -> UserRecord | None:
        normalized = email.strip().lower()
        with self._lock:
            user_id = self._email_index.get(normalized)
            return self._users.get(user_id) if user_id else None

    def get_user(self, user_id: str) -> User | None:
        with self._lock:
            record = self._users.get(user_id)
            return record.public() if record else None

    # --------------------------------------------------------------- projects

    def list_projects(self, user_id: str) -> list[Project]:
        with self._lock:
            return [
                project.model_copy(deep=True)
                for project_id in self._orders.get(user_id, [])
                if (project := self._projects.get(project_id)) is not None
            ]

    def get_project(self, user_id: str, project_id: str) -> Project | None:
        with self._lock:
            project = self._owned_project(user_id, project_id)
            return project.model_copy(deep=True) if project else None

    def create_project(
        self,
        user_id: str,
        *,
        name: str,
        document: DiagramDocument,
        description: str = "",
    ) -> Project:
        project = Project(
            id=str(uuid4()),
            name=name.strip() or "Untitled diagram",
            description=description,
            updatedAt=utcnow(),
            revision=0,
            document=document.model_copy(deep=True),
        )
        with self._lock:
            self._insert(user_id, project, front=True)
            return project.model_copy(deep=True)

    def rename_project(self, user_id: str, project_id: str, name: str) -> Project | None:
        with self._lock:
            project = self._owned_project(user_id, project_id)
            if project is None:
                return None
            trimmed = name.strip()
            if trimmed:
                project.name = trimmed
            project.updatedAt = utcnow()
            return project.model_copy(deep=True)

    def delete_project(self, user_id: str, project_id: str) -> bool:
        with self._lock:
            if self._owned_project(user_id, project_id) is None:
                return False
            self._projects.pop(project_id, None)
            self._owners.pop(project_id, None)
            order = self._orders.get(user_id, [])
            if project_id in order:
                order.remove(project_id)
            return True

    def duplicate_project(self, user_id: str, project_id: str) -> Project | None:
        with self._lock:
            source = self._owned_project(user_id, project_id)
            if source is None:
                return None
            copy = Project(
                id=str(uuid4()),
                name=f"{source.name} (copy)",
                description="",
                updatedAt=utcnow(),
                revision=0,
                document=source.document.model_copy(deep=True),
            )
            self._insert(user_id, copy, front=True)
            return copy.model_copy(deep=True)

    def save_document(
        self,
        user_id: str,
        project_id: str,
        *,
        document: DiagramDocument,
        revision: int,
    ) -> Project | None:
        with self._lock:
            project = self._owned_project(user_id, project_id)
            if project is None:
                return None
            if revision <= project.revision:
                raise RevisionConflict("A newer revision already exists.")
            project.document = document.model_copy(deep=True)
            project.revision = revision
            project.updatedAt = utcnow()
            return project.model_copy(deep=True)

    # ------------------------------------------------------------------ seeds

    def insert_seed_project(self, user_id: str, project: Project) -> None:
        with self._lock:
            self._insert(user_id, project.model_copy(deep=True), front=False)

    # ---------------------------------------------------------------- private

    def _owned_project(self, user_id: str, project_id: str) -> Project | None:
        if self._owners.get(project_id) != user_id:
            return None
        return self._projects.get(project_id)

    def _insert(self, user_id: str, project: Project, *, front: bool) -> None:
        self._projects[project.id] = project
        self._owners[project.id] = user_id
        order = self._orders.setdefault(user_id, [])
        if front:
            order.insert(0, project.id)
        else:
            order.append(project.id)


store = InMemoryStore()
