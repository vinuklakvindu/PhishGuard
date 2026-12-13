"""JWT callbacks and access-control helpers."""

from __future__ import annotations

from collections.abc import Callable
from functools import wraps
from typing import Any

from flask_jwt_extended import JWTManager, get_current_user, verify_jwt_in_request

from app.extensions import db
from app.models import User
from app.utils.errors import ApiError, error_response


def register_jwt_callbacks(jwt: JWTManager) -> None:
    @jwt.user_lookup_loader
    def load_user(_header: dict, data: dict) -> User | None:
        return db.session.get(User, int(data["sub"]))

    @jwt.token_in_blocklist_loader
    def is_revoked(_header: dict, data: dict) -> bool:
        user = db.session.get(User, int(data["sub"]))
        return user is None or data.get("tv") != user.token_version

    @jwt.expired_token_loader
    def expired(_header: dict, _data: dict):
        return error_response("TOKEN_EXPIRED", "Your session has expired.", 401)

    @jwt.revoked_token_loader
    def revoked(_header: dict, _data: dict):
        return error_response("TOKEN_REVOKED", "Please sign in again.", 401)

    @jwt.invalid_token_loader
    def invalid(_reason: str):
        return error_response("INVALID_TOKEN", "Please sign in again.", 401)

    @jwt.unauthorized_loader
    def unauthorized(_reason: str):
        return error_response("AUTH_REQUIRED", "Sign in to continue.", 401)


def login_required(view: Callable[..., Any]) -> Callable[..., Any]:
    @wraps(view)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        verify_jwt_in_request(locations=["headers"])
        return view(*args, **kwargs)

    return wrapper


def admin_required(view: Callable[..., Any]) -> Callable[..., Any]:
    @wraps(view)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        verify_jwt_in_request(locations=["headers"])
        if get_current_user().role != "admin":  # read from the database, not the token
            raise ApiError("FORBIDDEN", "Administrator access is required.", 403)
        return view(*args, **kwargs)

    return wrapper


def current_user() -> User:
    return get_current_user()


def optional_user() -> User | None:
    """The signed-in user, or None for guests. A bad or expired token is still an error."""
    if verify_jwt_in_request(optional=True, locations=["headers"]) is None:
        return None
    return get_current_user()
