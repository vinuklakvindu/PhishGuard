"""Keep the model_versions table in step with the artifact on disk."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from sqlalchemy import select, update

from app.extensions import db
from app.models import ModelVersion


def read_metrics(artifact_dir: Path) -> dict[str, Any]:
    path = artifact_dir / "metrics.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def register_model_version(artifact_dir: Path, version: str | None = None) -> ModelVersion:
    """Return the row for ``version`` (default: the one in metrics.json), creating it."""
    metrics = read_metrics(artifact_dir)
    name = version or metrics["version"]
    row = db.session.scalar(select(ModelVersion).where(ModelVersion.name == name))
    if row:
        return row
    db.session.execute(update(ModelVersion).values(is_active=False))
    best = name.rsplit("-", 2)[0]
    row = ModelVersion(name=name, algorithm=best, metrics=metrics.get("models", {}), is_active=True)
    db.session.add(row)
    db.session.commit()
    return row
