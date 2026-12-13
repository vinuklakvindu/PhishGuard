"""Validate, analyse, score, explain and (for signed-in users) store a scan."""

from __future__ import annotations

from typing import Any

from flask import current_app

from app.extensions import db
from app.ml.features import analyse_url, extract_features, highlight_spans
from app.ml.predict import Predictor, risk_level
from app.models import Scan, ScanFeature, User
from app.services.explanation_service import good_signs, warning_signs
from app.services.model_service import register_model_version
from app.services.tips_service import tips_for
from app.utils.errors import ApiError
from app.utils.time import iso, utcnow
from app.utils.urls import parse_url


def _predictor() -> Predictor:
    predictor = current_app.extensions.get("predictor")
    if predictor is None:
        raise ApiError("MODEL_UNAVAILABLE", "The detection model has not been trained yet.", 503)
    return predictor


def _payload(
    *,
    scan_id: int | None,
    url: str,
    normalised_url: str,
    level: str,
    probability: float,
    features: dict[str, float],
    warnings: list[dict[str, Any]],
    model_version: str,
    scanned_at: str | None,
) -> dict[str, Any]:
    return {
        "id": scan_id,
        "url": url,
        "normalised_url": normalised_url,
        "risk_level": level,
        "probability": probability,
        "warning_signs": warnings,
        "good_signs": good_signs(features),
        "tips": tips_for([w["feature"] for w in warnings]),
        "highlights": highlight_spans(analyse_url(normalised_url)),
        "features": features,
        "model_version": model_version,
        "scanned_at": scanned_at,
        "feedback": None,
    }


def create_scan(raw_url: str, user: User | None, *, commit: bool = True) -> dict[str, Any]:
    predictor = _predictor()
    parsed = parse_url(raw_url)  # rejects private targets before any lookup
    features = extract_features(parsed.url, age_lookup=current_app.config["AGE_LOOKUP"])
    probability = round(predictor.predict_probability(features), 4)
    level = risk_level(
        probability,
        current_app.config["RISK_LOW_THRESHOLD"],
        current_app.config["RISK_HIGH_THRESHOLD"],
    )
    warnings = warning_signs(features, predictor.importance)
    now = utcnow()

    scan_id = None
    if user is not None:
        version = register_model_version(current_app.config["MODEL_DIR"], predictor.version)
        scan = Scan(
            user_id=user.id,
            url=raw_url.strip(),
            normalised_url=parsed.url,
            risk_level=level,
            probability=probability,
            model_version_id=version.id,
            created_at=now,
            details=ScanFeature(features=features, warning_signs=warnings),
        )
        db.session.add(scan)
        if commit:
            db.session.commit()
        else:
            db.session.flush()
        scan_id = scan.id

    return _payload(
        scan_id=scan_id,
        url=raw_url.strip(),
        normalised_url=parsed.url,
        level=level,
        probability=probability,
        features=features,
        warnings=warnings,
        model_version=predictor.version,
        scanned_at=iso(now),
    )


def serialise_scan(scan: Scan, user: User) -> dict[str, Any]:
    payload = _payload(
        scan_id=scan.id,
        url=scan.url,
        normalised_url=scan.normalised_url,
        level=scan.risk_level,
        probability=scan.probability,
        features=scan.details.features,
        warnings=scan.details.warning_signs,
        model_version=scan.model_version.name,
        scanned_at=iso(scan.created_at),
    )
    mine = next((f for f in scan.feedback if f.user_id == user.id), None)
    if mine:
        payload["feedback"] = {"is_correct": mine.is_correct, "comment": mine.comment}
    return payload
