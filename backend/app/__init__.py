"""PhishGuard API application factory."""

from __future__ import annotations

import logging
import time
from typing import Any

from flask import Flask, Response, g, request
from werkzeug.middleware.proxy_fix import ProxyFix

from app.config import load_config
from app.extensions import cors, db, jwt, limiter, migrate

logger = logging.getLogger("phishguard")


def create_app(overrides: dict[str, Any] | None = None) -> Flask:
    app = Flask(__name__)
    app.config.update(load_config())
    app.config.update(overrides or {})
    for key in ("SECRET_KEY", "JWT_SECRET_KEY"):
        if not app.config.get(key):
            raise RuntimeError(f"Set the {key} environment variable.")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

    if app.config["TRUSTED_PROXIES"]:
        hops = app.config["TRUSTED_PROXIES"]
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=hops, x_proto=hops)  # type: ignore[method-assign]

    from app import models  # noqa: F401  (registers tables for migrations)

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    limiter.init_app(app)
    cors.init_app(
        app,
        resources={r"/api/*": {"origins": [app.config["FRONTEND_ORIGIN"]]}},
        supports_credentials=True,
        allow_headers=["Content-Type", "Authorization", "X-CSRF-TOKEN"],
    )

    from app.api import register_blueprints
    from app.seed import seed_command
    from app.utils.auth import register_jwt_callbacks
    from app.utils.errors import register_error_handlers

    register_jwt_callbacks(jwt)
    register_error_handlers(app)
    register_blueprints(app)
    app.cli.add_command(seed_command)
    _load_predictor(app)
    _register_request_logging(app)
    return app


def _load_predictor(app: Flask) -> None:
    from app.ml.predict import ModelNotAvailable, Predictor

    try:
        app.extensions["predictor"] = Predictor(app.config["MODEL_DIR"])
    except ModelNotAvailable as exc:
        app.extensions["predictor"] = None
        logger.warning("%s", exc)


def _register_request_logging(app: Flask) -> None:
    @app.before_request
    def start_timer() -> None:
        g.started = time.perf_counter()

    @app.after_request
    def log_request(response: Response) -> Response:
        # Scanned URLs may be sensitive, so bodies and query strings are never logged.
        elapsed = (time.perf_counter() - g.get("started", time.perf_counter())) * 1000
        logger.info(
            "%s %s %s %.0fms ip=%s",
            request.method,
            request.path,
            response.status_code,
            elapsed,
            request.remote_addr,
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "no-store"
        return response
