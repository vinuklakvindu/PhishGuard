"""URL validation, risk mapping, explanations, tips and the training pipeline."""

import json

import pytest
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from app.ml import train as t
from app.ml.build_dataset import build
from app.ml.make_sample_data import generate
from app.ml.predict import ModelNotAvailable, Predictor, risk_level
from app.services.explanation_service import good_signs, warning_signs
from app.services.tips_service import tips_for
from app.utils.urls import UrlValidationError, parse_url


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("example.com", "https://example.com"),
        ("  HTTP://Example.COM/Path?Q=1#F  ", "http://example.com/Path?Q=1#F"),
        ("example.com:8080/x", "https://example.com:8080/x"),
        ("http://user@example.com.", "http://user@example.com"),
        ("http://example.com\\a", "http://example.com/a"),
    ],
)
def test_normalisation(raw, expected):
    assert parse_url(raw).url == expected


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "   ",
        "ftp://example.com",
        "javascript:alert(1)",
        "mailto:a@b.com",
        "file:///etc/passwd",
        "https://",
        "http://exa mple.com",
        "http://bad<host>.com",
        "http://%31%32%37.0.0.1/",
        "http://example.com:99999",
        "https://example.com/" + "a" * 3000,
    ],
)
def test_rejects_invalid(raw):
    with pytest.raises(UrlValidationError):
        parse_url(raw)


@pytest.mark.parametrize(
    "raw",
    [
        "http://localhost",
        "http://app.localhost:3000",
        "http://intranet",
        "http://printer.local",
        "http://127.0.0.1",
        "http://10.0.0.5",
        "http://172.16.1.1",
        "http://192.168.1.1",
        "http://169.254.169.254/latest/meta-data",
        "http://0.0.0.0",
        "http://2130706433",
        "http://0x7f.0.0.1",
        "http://0177.0.0.1",
        "http://127.1",
        "http://[::1]",
        "http://[fe80::1]",
        "http://[::ffff:127.0.0.1]",
        "http://127。0。0。1",
        "http://user@127.0.0.1",
    ],
)
def test_blocks_private_and_local_targets(raw):
    with pytest.raises(UrlValidationError):
        parse_url(raw)


@pytest.mark.parametrize(
    ("probability", "level"),
    [(0, "low"), (0.349, "low"), (0.35, "medium"), (0.70, "medium"), (0.701, "high"), (1, "high")],
)
def test_risk_level(probability, level):
    assert risk_level(probability) == level


def test_warning_signs_are_sorted_by_importance():
    features = {"is_ip_address": 1, "uses_https": 0, "domain_age_days": -1}
    signs = warning_signs(features, {"uses_https": 0.5, "is_ip_address": 0.1})
    assert [s["feature"] for s in signs] == ["uses_https", "is_ip_address"]
    assert "HTTPS" in signs[0]["explanation"]


def test_good_signs():
    signs = good_signs({"domain_age_days": 900, "uses_https": 1, "is_ip_address": 0})
    assert [s["feature"] for s in signs] == ["domain_age_days", "uses_https", "is_ip_address"]


@pytest.mark.parametrize(
    "warnings",
    [
        [],
        ["is_ip_address"],
        ["is_ip_address", "uses_https", "url_length", "is_shortener", "dot_count"],
    ],
)
def test_between_two_and_four_tips(warnings):
    assert 2 <= len(tips_for(warnings)) <= 4


def test_sample_data_and_training(tmp_path):
    data = tmp_path / "sample.csv"
    generate(data, per_class=80)
    quick = {
        "logistic_regression": (
            Pipeline([("model", LogisticRegression(max_iter=3000))]),
            {"model__C": [1.0]},
        )
    }
    metrics = t.train(data, tmp_path / "out", grids=quick, folds=3)
    assert metrics["best_model"] == "logistic_regression"
    assert metrics["dataset"]["rows"] == 160
    assert (metrics["dataset"]["train"], metrics["dataset"]["test"]) == (112, 24)
    saved = json.loads((tmp_path / "out" / "metrics.json").read_text())
    assert saved["models"]["logistic_regression"]["confusion_matrix"]

    predictor = Predictor(tmp_path / "out")
    x, _ = t.load_dataset(data)
    assert 0 <= predictor.predict_probability(x.iloc[0].to_dict()) <= 1
    assert set(predictor.importance) == set(predictor.features)


def test_all_three_candidates_are_defined():
    assert set(t.candidates()) == {"logistic_regression", "random_forest", "gradient_boosting"}


def test_choose_best_uses_recall_as_tie_breaker():
    results = {"a": {"f1": 0.9, "recall": 0.8}, "b": {"f1": 0.9, "recall": 0.85}}
    assert t.choose_best(results) == "b"


@pytest.mark.parametrize("content", ["link,label\nx,1\n", "url,label\nhttps://example.com,0\n"])
def test_load_dataset_rejects_bad_files(tmp_path, content):
    path = tmp_path / "bad.csv"
    path.write_text(content)
    with pytest.raises(ValueError):
        t.load_dataset(path)


def test_load_dataset_without_age_column(tmp_path, monkeypatch):
    path = tmp_path / "raw.csv"
    path.write_text("url,label\nhttps://example.com,0\nhttp://1.2.3.4/login,1\nftp://x,1\n")
    x, y = t.load_dataset(path)
    assert len(y) == 2 and x["domain_age_unknown"].tolist() == [1, 1]
    monkeypatch.setattr(t, "lookup_domain_age", lambda _d: 5)
    x, _ = t.load_dataset(path, use_whois=True)
    assert x["domain_age_days"].tolist() == [5, -1]


def test_missing_model(tmp_path):
    with pytest.raises(ModelNotAvailable):
        Predictor(tmp_path)


@pytest.mark.parametrize(
    "phishing",
    [
        "phish_id,url\n1,http://bad.xyz/a\n2,http://bad.top/b\n",
        "http://bad.xyz/a\nhttp://bad.top/b\n",
    ],
)
def test_build_dataset(tmp_path, phishing):
    (tmp_path / "p.csv").write_text(phishing)
    (tmp_path / "t.csv").write_text("1,google.com\n2,github.com\n3,python.org\n")
    (tmp_path / "l.txt").write_text("https://google.com/about\n")
    rows = build(
        tmp_path / "p.csv", tmp_path / "t.csv", tmp_path / "out.csv", tmp_path / "l.txt", 10
    )
    assert rows == 4
