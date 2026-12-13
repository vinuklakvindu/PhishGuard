from __future__ import annotations

from flask import Blueprint, Response, current_app, jsonify
from flask_jwt_extended import (
    create_access_token,
    create_refresh_token,
    get_current_user,
    jwt_required,
    set_refresh_cookies,
    unset_jwt_cookies,
    verify_jwt_in_request,
)
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.api.schemas import DeleteAccountIn, LoginIn, ProfileIn, RegisterIn
from app.extensions import db, limiter
from app.models import User
from app.utils.auth import current_user, login_required
from app.utils.errors import ApiError
from app.utils.request import parse_body

bp = Blueprint("auth", __name__)


def _auth_limit() -> str:
    return current_app.config["AUTH_LIMIT"]


def _session_response(user: User, status: int = 200) -> tuple[Response, int]:
    claims = {"tv": user.token_version}
    access = create_access_token(identity=str(user.id), additional_claims=claims)
    refresh = create_refresh_token(identity=str(user.id), additional_claims=claims)
    response = jsonify(access_token=access, user=user.to_dict())
    set_refresh_cookies(response, refresh)
    return response, status


@bp.post("/auth/register")
@limiter.limit(_auth_limit)
def register():
    body = parse_body(RegisterIn)
    user = User(name=body.name, email=body.email.lower(), role="user")
    user.set_password(body.password)
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError as exc:
        db.session.rollback()
        raise ApiError("EMAIL_TAKEN", "An account with this email already exists.", 409) from exc
    return _session_response(user, 201)


@bp.post("/auth/login")
@limiter.limit(_auth_limit)
def login():
    body = parse_body(LoginIn)
    user = db.session.scalar(select(User).where(User.email == body.email.lower()))
    if user is None or not user.check_password(body.password):
        raise ApiError("INVALID_CREDENTIALS", "Email or password is incorrect.", 401)
    return _session_response(user)


@bp.post("/auth/refresh")
@jwt_required(refresh=True, locations=["cookies"])
def refresh():
    return _session_response(get_current_user())


@bp.post("/auth/logout")
def logout():
    try:
        if verify_jwt_in_request(refresh=True, locations=["cookies"]):
            get_current_user().token_version += 1
            db.session.commit()
    except Exception:  # an expired or missing cookie must still be cleared
        db.session.rollback()
    response = jsonify(ok=True)
    unset_jwt_cookies(response)
    return response


@bp.get("/auth/me")
@login_required
def me():
    return current_user().to_dict()


@bp.patch("/auth/me")
@login_required
@limiter.limit(_auth_limit)
def update_me():
    body = parse_body(ProfileIn)
    user = current_user()
    if body.name:
        user.name = body.name
    if body.new_password:
        if not user.check_password(body.current_password or ""):
            raise ApiError(
                "INVALID_PASSWORD",
                "Your current password is incorrect.",
                403,
                {"current_password": "Incorrect password."},
            )
        user.set_password(body.new_password)
        user.token_version += 1
    db.session.commit()
    return _session_response(user)


@bp.delete("/auth/me")
@login_required
@limiter.limit(_auth_limit)
def delete_me():
    body = parse_body(DeleteAccountIn)
    user = current_user()
    if not user.check_password(body.password):
        raise ApiError("INVALID_PASSWORD", "Your password is incorrect.", 403)
    admins = db.session.scalar(select(func.count(User.id)).where(User.role == "admin"))
    if user.role == "admin" and admins == 1:
        raise ApiError("LAST_ADMIN", "The only administrator account cannot be deleted.", 409)
    db.session.delete(user)
    db.session.commit()
    response = jsonify(ok=True)
    unset_jwt_cookies(response)
    return response
