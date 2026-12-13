from __future__ import annotations

from flask import Blueprint, Response, request

from app.extensions import db
from app.services.history_service import MAX_EXPORT_ROWS, history_query, summary, to_csv
from app.utils.auth import current_user, login_required
from app.utils.request import int_arg

bp = Blueprint("history", __name__)


@bp.get("/history")
@login_required
def history():
    page = db.paginate(
        history_query(current_user().id, request.args),
        page=int_arg("page", 1, 1_000_000),
        per_page=int_arg("page_size", 10, 100),
        error_out=False,
    )
    return {
        "items": [summary(s) for s in page.items],
        "page": page.page,
        "page_size": page.per_page,
        "total": page.total,
        "pages": page.pages,
    }


@bp.get("/history/export")
@login_required
def export():
    query = history_query(current_user().id, request.args).limit(MAX_EXPORT_ROWS)
    return Response(
        to_csv(list(db.session.scalars(query))),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=phishguard-history.csv"},
    )
