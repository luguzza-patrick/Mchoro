"""Password hashing, JWT issuing, and the bearer-token dependency."""

from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from typing import Annotated

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash

from .errors import ApiError
from .models import User
from .store import store

SECRET_KEY = os.getenv("REPORTIFY_SECRET_KEY", "reportify-dev-secret-change-me-please")
ALGORITHM = "HS256"
ACCESS_TOKEN_TTL = timedelta(days=7)

_password_hash = PasswordHash.recommended()
_bearer = HTTPBearer(auto_error=False, description="Bearer access token")


def hash_password(password: str) -> str:
    return _password_hash.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _password_hash.verify(password, password_hash)
    except Exception:
        return False


def create_access_token(user: User) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user.id,
        "email": user.email,
        "iat": now,
        "exp": now + ACCESS_TOKEN_TTL,
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> str:
    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={"require": ["exp", "sub"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise ApiError(401, "The bearer token has expired.", "token_expired") from exc
    except jwt.InvalidTokenError as exc:
        raise ApiError(401, "Invalid bearer token.", "invalid_token") from exc

    subject = payload.get("sub")
    if not isinstance(subject, str) or not subject:
        raise ApiError(401, "Invalid bearer token.", "invalid_token")
    return subject


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise ApiError(401, "Authentication required.", "unauthorized")

    user = store.get_user(decode_access_token(credentials.credentials))
    if user is None:
        raise ApiError(401, "Invalid bearer token.", "invalid_token")
    return user
