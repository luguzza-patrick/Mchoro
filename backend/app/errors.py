"""Application errors and JSON handlers matching the ErrorResponse schema."""

from __future__ import annotations

import logging
from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)


class ApiError(Exception):
    """An error that serializes to the documented ErrorResponse shape."""

    def __init__(self, status_code: int, message: str, code: str | None = None):
        super().__init__(message)
        self.status_code = status_code
        self.message = message
        self.code = code

    @property
    def body(self) -> dict[str, str]:
        payload = {"message": self.message}
        if self.code is not None:
            payload["code"] = self.code
        return payload


def _error(status_code: int, message: str, code: str | None = None) -> JSONResponse:
    payload: dict[str, Any] = {"message": message}
    if code is not None:
        payload["code"] = code
    return JSONResponse(status_code=status_code, content=payload)


def _validation_payload(exc: RequestValidationError) -> tuple[str, str]:
    errors = exc.errors()
    is_document_error = any("document" in [str(part) for part in error.get("loc", ())] for error in errors)

    if errors:
        first = errors[0]
        location = ".".join(str(part) for part in first.get("loc", ()) if part != "body")
        message = first.get("msg", "Invalid request body.")
        message = message.removeprefix("Value error, ")
        if location:
            message = f"{location}: {message}"
    else:
        message = "Invalid request body."

    return message, "invalid_document" if is_document_error else "invalid_request"


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def handle_api_error(_request: Request, exc: ApiError) -> JSONResponse:
        return _error(exc.status_code, exc.message, exc.code)

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_request: Request, exc: RequestValidationError) -> JSONResponse:
        message, code = _validation_payload(exc)
        return _error(400, message, code)

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_error(_request: Request, exc: StarletteHTTPException) -> JSONResponse:
        detail = exc.detail if isinstance(exc.detail, str) else HTTPStatus(exc.status_code).phrase
        code = "not_found" if exc.status_code == 404 else "http_error"
        return _error(exc.status_code, detail, code)

    @app.exception_handler(Exception)
    async def handle_unexpected_error(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled server error", exc_info=exc)
        return _error(500, "An unexpected server error occurred.", "internal_error")
