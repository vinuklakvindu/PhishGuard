"""Turn feature values into plain-language warning signs and good signs."""

from __future__ import annotations

from app.ml.features import FEATURE_INFO

MAX_GOOD_SIGNS = 4


def warning_signs(
    features: dict[str, float], importance: dict[str, float]
) -> list[dict[str, object]]:
    """Signs present in this URL, most influential (for the model) first."""
    present = [
        key
        for key, info in FEATURE_INFO.items()
        if key in features and info.is_warning(features[key])
    ]
    present.sort(key=lambda key: -importance.get(key, 0.0))
    return [
        {
            "feature": key,
            "name": FEATURE_INFO[key].name,
            "explanation": FEATURE_INFO[key].warning_text,
            "value": features[key],
            "importance": importance.get(key, 0.0),
        }
        for key in present
    ]


def good_signs(features: dict[str, float]) -> list[dict[str, str]]:
    # Age and HTTPS are the most informative reassurances, so they come first.
    order = ["domain_age_days", "uses_https"]
    order += [key for key in FEATURE_INFO if key not in order]
    signs: list[dict[str, str]] = []
    for key in order:
        info = FEATURE_INFO[key]
        if info.is_good and info.good_text and key in features and info.is_good(features[key]):
            signs.append({"feature": key, "name": info.name, "explanation": info.good_text})
    return signs[:MAX_GOOD_SIGNS]
