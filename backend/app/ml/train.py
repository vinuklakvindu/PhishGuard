"""Train, compare and save the phishing classifiers.

python -m app.ml.train --data path/to/data.csv
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from app.ml.features import (
    FEATURE_ORDER,
    UNKNOWN_AGE,
    extract_features,
    lookup_domain_age,
)
from app.ml.make_sample_data import SAMPLE_PATH
from app.utils.urls import UrlValidationError

ARTIFACT_DIR = Path(__file__).parent / "artifacts"
SEED = 42


@dataclass
class Split:
    x_train: pd.DataFrame
    x_val: pd.DataFrame
    x_test: pd.DataFrame
    y_train: pd.Series
    y_val: pd.Series
    y_test: pd.Series


def load_dataset(path: Path, *, use_whois: bool = False) -> tuple[pd.DataFrame, pd.Series]:
    """Read ``url,label[,domain_age_days]`` and compute the feature matrix.

    Without ``use_whois`` (or an age column) the domain age is marked unknown.
    """
    frame = pd.read_csv(path)
    missing = {"url", "label"} - set(frame.columns)
    if missing:
        raise ValueError(f"Dataset is missing columns: {', '.join(sorted(missing))}")
    frame = frame.dropna(subset=["url", "label"]).drop_duplicates(subset="url")

    rows: list[dict[str, float]] = []
    labels: list[int] = []
    for record in frame.to_dict("records"):
        given = record.get("domain_age_days")
        if given is not None and not pd.isna(given):
            lookup = lambda _domain, age=int(given): age  # noqa: E731
        elif use_whois:
            lookup = lookup_domain_age
        else:
            lookup = lambda _domain: UNKNOWN_AGE  # noqa: E731
        try:
            rows.append(extract_features(str(record["url"]), age_lookup=lookup))
        except UrlValidationError:
            continue
        labels.append(int(record["label"]))

    if set(labels) != {0, 1}:
        raise ValueError("Dataset needs valid URLs for both labels (0 and 1).")
    return pd.DataFrame(rows, columns=list(FEATURE_ORDER)), pd.Series(labels, name="label")


def split_data(x: pd.DataFrame, y: pd.Series, seed: int = SEED) -> Split:
    """Stratified 70 / 15 / 15 split."""
    x_train, x_rest, y_train, y_rest = train_test_split(
        x, y, test_size=0.30, stratify=y, random_state=seed
    )
    x_val, x_test, y_val, y_test = train_test_split(
        x_rest, y_rest, test_size=0.50, stratify=y_rest, random_state=seed
    )
    return Split(x_train, x_val, x_test, y_train, y_val, y_test)


def _regularisation_grid() -> dict[str, list[Any]]:
    """scikit-learn 1.10 renamed C to alpha (= 1 / C)."""
    if "alpha" in LogisticRegression().get_params():
        return {"model__alpha": [10.0, 1.0, 0.1]}
    return {"model__C": [0.1, 1.0, 10.0]}


def candidates(seed: int = SEED) -> dict[str, tuple[Pipeline, dict[str, list[Any]]]]:
    return {
        "logistic_regression": (
            Pipeline(
                [
                    ("scale", StandardScaler()),
                    ("model", LogisticRegression(max_iter=5000, random_state=seed)),
                ]
            ),
            {**_regularisation_grid(), "model__class_weight": [None, "balanced"]},
        ),
        "random_forest": (
            Pipeline([("model", RandomForestClassifier(random_state=seed))]),
            {
                "model__n_estimators": [200],
                "model__max_depth": [None, 12],
                "model__min_samples_leaf": [1, 3],
            },
        ),
        "gradient_boosting": (
            Pipeline([("model", HistGradientBoostingClassifier(random_state=seed))]),
            {
                "model__learning_rate": [0.05, 0.1],
                "model__max_depth": [None, 6],
                "model__max_iter": [100, 200],
            },
        ),
    }


def evaluate(model: Pipeline, x: pd.DataFrame, y: pd.Series) -> dict[str, Any]:
    predicted = model.predict(x)
    probability = model.predict_proba(x)[:, 1]
    return {
        "precision": round(float(precision_score(y, predicted, zero_division=0)), 4),
        "recall": round(float(recall_score(y, predicted, zero_division=0)), 4),
        "f1": round(float(f1_score(y, predicted, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y, probability)), 4),
        "confusion_matrix": confusion_matrix(y, predicted, labels=[0, 1]).tolist(),
    }


def choose_best(results: dict[str, dict[str, Any]]) -> str:
    """Highest test F1, with recall as the tie-breaker."""
    return max(results, key=lambda name: (results[name]["f1"], results[name]["recall"]))


def train(
    data_path: Path,
    artifact_dir: Path = ARTIFACT_DIR,
    *,
    use_whois: bool = False,
    grids: dict[str, tuple[Pipeline, dict[str, list[Any]]]] | None = None,
    folds: int = 5,
) -> dict[str, Any]:
    """Run the whole experiment and write the three artifact files."""
    x, y = load_dataset(data_path, use_whois=use_whois)
    split = split_data(x, y)
    cv = StratifiedKFold(n_splits=folds, shuffle=True, random_state=SEED)

    fitted: dict[str, Pipeline] = {}
    results: dict[str, dict[str, Any]] = {}
    for name, (pipeline, grid) in (grids or candidates()).items():
        search = GridSearchCV(pipeline, grid, scoring="f1", cv=cv, n_jobs=-1)
        search.fit(split.x_train, split.y_train)
        fitted[name] = search.best_estimator_
        results[name] = {
            **evaluate(search.best_estimator_, split.x_test, split.y_test),
            "validation": evaluate(search.best_estimator_, split.x_val, split.y_val),
            "cv_f1": round(float(search.best_score_), 4),
            "best_params": search.best_params_,
        }

    best = choose_best(results)
    importance = permutation_importance(
        fitted[best], split.x_val, split.y_val, scoring="f1", n_repeats=10, random_state=SEED
    )
    ranked = {
        name: round(float(value), 6)
        for name, value in sorted(
            zip(FEATURE_ORDER, np.asarray(importance.importances_mean), strict=True),
            key=lambda item: -item[1],
        )
    }

    now = datetime.now(timezone.utc)
    version = f"{best}-{now:%Y%m%d-%H%M%S}"
    metrics = {
        "version": version,
        "trained_at": now.isoformat(),
        "best_model": best,
        "dataset": {
            "file": data_path.name,
            "is_sample": data_path.resolve() == SAMPLE_PATH.resolve(),
            "rows": len(y),
            "phishing": int(y.sum()),
            "legitimate": int((y == 0).sum()),
            "train": len(split.y_train),
            "validation": len(split.y_val),
            "test": len(split.y_test),
        },
        "seed": SEED,
        "models": results,
    }

    artifact_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {"model": fitted[best], "features": list(FEATURE_ORDER), "version": version},
        artifact_dir / "model.joblib",
    )
    (artifact_dir / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    (artifact_dir / "feature_importance.json").write_text(
        json.dumps(ranked, indent=2), encoding="utf-8"
    )
    return metrics


def register_in_database(artifact_dir: Path) -> None:
    """Record the model as a ModelVersion row, if the database is reachable."""
    from app import create_app
    from app.services.model_service import register_model_version

    try:
        app = create_app()
        with app.app_context():
            register_model_version(artifact_dir)
        print("Recorded the model version in the database.")
    except Exception as exc:
        print(
            f"Model saved, but it could not be recorded in the database ({type(exc).__name__}). "
            "The API records it on the next scan."
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Train the PhishGuard classifiers.")
    parser.add_argument("--data", type=Path, default=SAMPLE_PATH, help="CSV with url,label")
    parser.add_argument("--out", type=Path, default=ARTIFACT_DIR)
    parser.add_argument("--whois", action="store_true", help="look up domain ages (slow)")
    parser.add_argument("--no-db", action="store_true", help="do not write a ModelVersion row")
    args = parser.parse_args()

    metrics = train(args.data, args.out, use_whois=args.whois)
    print(f"\n{'model':22}{'precision':>10}{'recall':>8}{'f1':>8}{'roc_auc':>9}")
    for name, m in metrics["models"].items():
        print(
            f"{name:22}{m['precision']:>10.4f}{m['recall']:>8.4f}{m['f1']:>8.4f}{m['roc_auc']:>9.4f}"
        )
    print(f"\nSelected: {metrics['best_model']}")
    if metrics["dataset"]["is_sample"]:
        print("NOTE: synthetic sample data. Do not report these scores as real performance.")
    if not args.no_db:
        register_in_database(args.out)


if __name__ == "__main__":
    main()
