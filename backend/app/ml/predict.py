"""Load the trained model once and score feature vectors."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import joblib
import pandas as pd


class ModelNotAvailable(RuntimeError):
    """No usable model artifact exists."""


class Predictor:
    def __init__(self, artifact_dir: Path) -> None:
        model_path = artifact_dir / "model.joblib"
        if not model_path.exists():
            raise ModelNotAvailable(f"No model at {model_path}. Run: python -m app.ml.train")
        # joblib uses pickle: only ever load artifacts that this project trained.
        bundle: dict[str, Any] = joblib.load(model_path)
        self._model = bundle["model"]
        self.features: list[str] = bundle["features"]
        self.version: str = bundle["version"]
        importance_path = artifact_dir / "feature_importance.json"
        self.importance: dict[str, float] = (
            json.loads(importance_path.read_text(encoding="utf-8"))
            if importance_path.exists()
            else {}
        )

    def predict_probability(self, features: dict[str, float]) -> float:
        frame = pd.DataFrame([[features[name] for name in self.features]], columns=self.features)
        return float(self._model.predict_proba(frame)[0, 1])


def risk_level(probability: float, low: float = 0.35, high: float = 0.70) -> str:
    """Low below ``low``, High above ``high``, Medium in between (inclusive)."""
    if probability < low:
        return "low"
    if probability > high:
        return "high"
    return "medium"
