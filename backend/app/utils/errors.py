"""One JSON error shape for the whole API."""

from __future__ import annotations

from typing import Any

from flask import Flask, Response, jsonify
from pydantic import ValidationError
from werkzeug.exceptions import HTTPException

from app.utils.urls import UrlValidationError


class ApiError(Exception):
    def __init__(
        self, code: str, message: str, status: int = 400, details: dict[str, Any] | None = None
    ) -> None:
        super().__init__(message)
        self.code, self.message, self.status = code, message, status
        self.details = details or {}


def error_response(
    code: str, message: str, status: int, details: dict[str, Any] | None = None
) -> tuple[Response, int]:
    return jsonify(error={"code": code, "message": message, "details": details or {}}), status


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(ApiError)
    def handle_api_error(error: ApiError):
        return error_response(error.code, error.message, error.status, error.details)

    @app.errorhandler(UrlValidationError)
    def handle_url_error(error: UrlValidationError):
        return error_response("INVALID_URL", str(error), 422)

    @app.errorhandler(ValidationError)
    def handle_validation(error: ValidationError):
        details = {
            ".".join(str(p) for p in e["loc"]) or "body": e["msg"].removeprefix("Value error, ")
            for e in error.errors()
        }
        return error_response("VALIDATION_ERROR", "Check the highlighted fields.", 422, details)

    @app.errorhandler(HTTPException)
    def handle_http(error: HTTPException):
        status = error.code or 500
        if status == 429:
            return error_response("RATE_LIMITED", "Too many requests. Wait a minute.", 429)
        codes = {404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED", 413: "PAYLOAD_TOO_LARGE"}
        return error_response(codes.get(status, "BAD_REQUEST"), error.description or "", status)

    @app.errorhandler(Exception)
    def handle_unexpected(error: Exception):
        app.logger.exception("Unhandled error")
        return error_response("INTERNAL_ERROR", "Something went wrong on our side.", 500)
