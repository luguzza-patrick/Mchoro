"""Project CRUD, document saves, and duplication."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from ..auth import get_current_user
from ..errors import ApiError
from ..models import (
    CreateProjectRequest,
    Project,
    RenameProjectRequest,
    SaveDocumentRequest,
    User,
)
from ..store import RevisionConflict, store

router = APIRouter(prefix="/api/v1/projects", tags=["Projects"])

CurrentUser = Annotated[User, Depends(get_current_user)]


def _not_found() -> ApiError:
    return ApiError(404, "Project not found.", "not_found")


@router.get(
    "",
    response_model=list[Project],
    response_model_exclude_none=True,
    summary="List projects",
)
def list_projects(current_user: CurrentUser) -> list[Project]:
    return store.list_projects(current_user.id)


@router.post(
    "",
    response_model=Project,
    response_model_exclude_none=True,
    status_code=status.HTTP_201_CREATED,
    summary="Create a project",
)
def create_project(payload: CreateProjectRequest, current_user: CurrentUser) -> Project:
    return store.create_project(
        current_user.id,
        name=payload.name,
        document=payload.document,
    )


@router.get(
    "/{project_id}",
    response_model=Project,
    response_model_exclude_none=True,
    summary="Open a project",
)
def get_project(project_id: str, current_user: CurrentUser) -> Project:
    project = store.get_project(current_user.id, project_id)
    if project is None:
        raise _not_found()
    return project


@router.patch(
    "/{project_id}",
    response_model=Project,
    response_model_exclude_none=True,
    summary="Rename a project",
)
def rename_project(
    project_id: str,
    payload: RenameProjectRequest,
    current_user: CurrentUser,
) -> Project:
    project = store.rename_project(current_user.id, project_id, payload.name)
    if project is None:
        raise _not_found()
    return project


@router.delete(
    "/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a project",
)
def delete_project(project_id: str, current_user: CurrentUser) -> Response:
    if not store.delete_project(current_user.id, project_id):
        raise _not_found()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put(
    "/{project_id}/document",
    response_model=Project,
    response_model_exclude_none=True,
    summary="Save a project document",
)
def save_project_document(
    project_id: str,
    payload: SaveDocumentRequest,
    current_user: CurrentUser,
) -> Project:
    try:
        project = store.save_document(
            current_user.id,
            project_id,
            document=payload.document,
            revision=payload.revision,
        )
    except RevisionConflict as exc:
        raise ApiError(
            409,
            "Save conflict: a newer revision already exists.",
            "revision_conflict",
        ) from exc

    if project is None:
        raise _not_found()
    return project


@router.post(
    "/{project_id}/duplicate",
    response_model=Project,
    response_model_exclude_none=True,
    status_code=status.HTTP_201_CREATED,
    summary="Duplicate a project",
)
def duplicate_project(project_id: str, current_user: CurrentUser) -> Project:
    project = store.duplicate_project(current_user.id, project_id)
    if project is None:
        raise _not_found()
    return project
