from flask import Flask

from app.api import admin, auth, history, learn, scans, stats

PREFIX = "/api/v1"


def register_blueprints(app: Flask) -> None:
    for module in (auth, scans, history, stats, admin, learn):
        app.register_blueprint(module.bp, url_prefix=PREFIX)

    @app.get(f"{PREFIX}/health")
    def health() -> dict[str, object]:
        return {"status": "ok", "model_loaded": app.extensions.get("predictor") is not None}
