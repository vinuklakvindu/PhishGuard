from __future__ import annotations

from flask import Blueprint, current_app
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request
from flask_limiter.util import get_remote_address
from sqlalchemy import select

from app.api.schemas import BulkScanIn, FeedbackIn, ScanIn
from app.extensions import db, limiter
from app.models import Feedback, Scan
from app.services.scan_service import create_scan, serialise_scan
from app.utils.auth import current_user, login_required, optional_user
from app.utils.errors import ApiError
from app.utils.request import parse_body
from app.utils.urls import UrlValidationError

bp = Blueprint("scans", __name__)


def _identity() -> str | None:
    try:
        verify_jwt_in_request(optional=True, locations=["headers"])
        return get_jwt_identity()
    except Exception:  # the view reports the token error; limit such calls by IP
        return None


def _scan_key() -> str:
    identity = _identity()
    return f"user:{identity}" if identity else f"ip:{get_remote_address()}"


def _scan_limit() -> str:
    return current_app.config["USER_SCAN_LIMIT" if _identity() else "GUEST_SCAN_LIMIT"]


def _owned_scan(scan_id: int) -> Scan:
    scan = db.session.get(Scan, scan_id)
    user = current_user()
    # "Not found" rather than "forbidden", so ids cannot be probed.
    if scan is None or (scan.user_id != user.id and user.role != "admin"):
        raise ApiError("NOT_FOUND", "Scan not found.", 404)
    return scan


@bp.post("/scans")
@limiter.limit(_scan_limit, key_func=_scan_key)
def scan():
    user = optional_user()
    body = parse_body(ScanIn)
    return create_scan(body.url, user), 201 if user else 200


@bp.post("/scans/bulk")
@login_required
@limiter.limit(_scan_limit, key_func=_scan_key)
def bulk_scan():
    body = parse_body(BulkScanIn)
    user = current_user()
    results = []
    for url in body.urls:
        try:
            results.append({"url": url, "ok": True, "result": create_scan(url, user)})
        except UrlValidationError as exc:
            error = {"code": "INVALID_URL", "message": str(exc)}
            results.append({"url": url, "ok": False, "error": error})
    return {"results": results}


@bp.get("/scans/<int:scan_id>")
@login_required
def get_scan(scan_id: int):
    return serialise_scan(_owned_scan(scan_id), current_user())


@bp.delete("/scans/<int:scan_id>")
@login_required
def delete_scan(scan_id: int):
    db.session.delete(_owned_scan(scan_id))
    db.session.commit()
    return "", 204


@bp.post("/scans/<int:scan_id>/feedback")
@login_required
def feedback(scan_id: int):
    scan = _owned_scan(scan_id)
    body = parse_body(FeedbackIn)
    user = current_user()
    row = db.session.scalar(
        select(Feedback).where(Feedback.scan_id == scan.id, Feedback.user_id == user.id)
    )
    if row is None:
        row = Feedback(scan_id=scan.id, user_id=user.id)
        db.session.add(row)
    row.is_correct, row.comment = body.is_correct, body.comment or None
    db.session.commit()
    return {"is_correct": row.is_correct, "comment": row.comment}, 201
