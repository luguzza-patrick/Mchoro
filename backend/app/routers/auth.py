"""Authentication endpoints: register, login, and current user."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, status

from ..auth import create_access_token, get_current_user, hash_password, verify_password
from ..errors import ApiError
from ..models import LoginRequest, RegisterRequest, TokenResponse, User
from ..store import store

router = APIRouter(prefix="/api/v1/auth", tags=["Auth"])


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register an account",
)
def register(payload: RegisterRequest) -> TokenResponse:
    if store.find_user_by_email(payload.email) is not None:
        raise ApiError(409, "An account with that email already exists.", "email_taken")

    user = store.create_user(
        email=str(payload.email),
        name=payload.name,
        password_hash=hash_password(payload.password),
    )
    return TokenResponse(access_token=create_access_token(user), user=user)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Log in and receive a bearer token",
)
def login(payload: LoginRequest) -> TokenResponse:
    record = store.find_user_by_email(payload.email)
    if record is None or not verify_password(payload.password, record.password_hash):
        raise ApiError(401, "Invalid email or password.", "invalid_credentials")

    user = record.public()
    return TokenResponse(access_token=create_access_token(user), user=user)


@router.get("/me", response_model=User, summary="Get the authenticated user")
def me(current_user: Annotated[User, Depends(get_current_user)]) -> User:
    return current_user
