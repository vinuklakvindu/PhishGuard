from flask import Blueprint

from app.services.stats_service import user_stats
from app.utils.auth import current_user, login_required

bp = Blueprint("stats", __name__)


@bp.get("/stats/me")
@login_required
def my_stats():
    return user_stats(current_user().id)
