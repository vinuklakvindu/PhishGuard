from __future__ import annotations

from flask import Blueprint, current_app
from sqlalchemy import select
from sqlalchemy.orm import joinedload

from app.extensions import db
from app.models import Feedback, ModelVersion
from app.services.model_service import read_metrics
from app.services.stats_service import admin_overview
from app.utils.auth import admin_required
from app.utils.request import int_arg
from app.utils.time import iso

bp = Blueprint("admin", __name__)


@bp.get("/admin/overview")
@admin_required
def overview():
    return admin_overview()


@bp.get("/admin/model")
@admin_required
def model():
    metrics = read_metrics(current_app.config["MODEL_DIR"])
    predictor = current_app.extensions.get("predictor")
    current = None
    if predictor:
        row = db.session.scalar(select(ModelVersion).where(ModelVersion.name == predictor.version))
        current = {
            "name": predictor.version,
            "algorithm": predictor.version.rsplit("-", 2)[0],
            "created_at": iso(row.created_at) if row else metrics.get("trained_at"),
        }
    return {
        "current": current,
        "metrics": metrics or None,
        "feature_importance": predictor.importance if predictor else {},
    }


@bp.get("/admin/feedback")
@admin_required
def feedback_list():
    query = (
        select(Feedback)
        .options(joinedload(Feedback.scan), joinedload(Feedback.user))
        .order_by(Feedback.created_at.desc(), Feedback.id.desc())
    )
    page = db.paginate(
        query,
        page=int_arg("page", 1, 1_000_000),
        per_page=int_arg("page_size", 10, 100),
        error_out=False,
    )
    return {
        "items": [
            {
                "id": f.id,
                "scan_id": f.scan_id,
                "url": f.scan.normalised_url,
                "risk_level": f.scan.risk_level,
                "probability": f.scan.probability,
                "user_email": f.user.email,
                "is_correct": f.is_correct,
                "comment": f.comment,
                "created_at": iso(f.created_at),
            }
            for f in page.items
        ],
        "page": page.page,
        "page_size": page.per_page,
        "total": page.total,
        "pages": page.pages,
    }
