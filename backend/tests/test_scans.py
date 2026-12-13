from datetime import datetime

import pytest

from app.extensions import db
from app.models import Scan

API = "/api/v1"
PHISH = "http://paypal.com.verify.ab12cd.xyz/login"


def scan(client, url, headers=None):
    return client.post(f"{API}/scans", json={"url": url}, headers=headers or {})


def test_guest_scan_is_not_saved(client):
    response = scan(client, PHISH)
    body = response.get_json()
    assert response.status_code == 200 and body["id"] is None
    assert body["risk_level"] == "high" and body["probability"] > 0.7
    assert {"brand_in_subdomain_or_path", "uses_https"} <= {
        w["feature"] for w in body["warning_signs"]
    }
    assert 2 <= len(body["tips"]) <= 4 and body["highlights"]
    assert db.session.query(Scan).count() == 0


def test_safe_url_and_scheme_is_added(client):
    body = scan(client, "google.com").get_json()
    assert body["normalised_url"] == "https://google.com"
    assert body["risk_level"] == "low" and body["good_signs"]


@pytest.mark.parametrize(
    "url", ["ftp://x.com", "http://127.0.0.1", "http://192.168.10.5/a", "http://localhost", ""]
)
def test_scan_rejects_bad_targets(client, url):
    response = scan(client, url)
    assert response.status_code == 422
    assert response.get_json()["error"]["code"] == "INVALID_URL"


def test_scan_rejects_oversized_input(client):
    assert scan(client, "a" * 3000).status_code == 422
    assert scan(client, "a" * 70_000).status_code == 413


def test_saved_scan_can_be_read_rated_and_deleted(client, register):
    owner = register()
    other = register("other@example.com")
    created = scan(client, PHISH, owner)
    assert created.status_code == 201
    scan_id = created.get_json()["id"]
    url = f"{API}/scans/{scan_id}"

    for method in (client.get, client.delete):
        assert method(url, headers=other).status_code == 404

    rate = {"is_correct": False, "comment": "it is mine"}
    assert client.post(f"{url}/feedback", json=rate, headers=owner).status_code == 201
    client.post(f"{url}/feedback", json={"is_correct": True}, headers=owner)
    stored = client.get(url, headers=owner).get_json()
    assert stored["feedback"] == {"is_correct": True, "comment": None}
    assert stored["warning_signs"] == created.get_json()["warning_signs"]

    assert client.delete(url, headers=owner).status_code == 204
    assert client.get(url, headers=owner).status_code == 404


def test_bulk_scan(client, register):
    headers = register()
    assert client.post(f"{API}/scans/bulk", json={"urls": ["a.com"]}).status_code == 401
    too_many = {"urls": ["a.com"] * 21}
    assert client.post(f"{API}/scans/bulk", json=too_many, headers=headers).status_code == 422
    body = client.post(
        f"{API}/scans/bulk", json={"urls": ["google.com", "http://10.0.0.1"]}, headers=headers
    ).get_json()
    assert [r["ok"] for r in body["results"]] == [True, False]


def seed_history(client, headers):
    for url, day in [(PHISH, "2026-01-05"), ("google.com", "2026-02-10"), ("github.com/a_b", None)]:
        scan_id = scan(client, url, headers).get_json()["id"]
        if day:
            db.session.get(Scan, scan_id).created_at = datetime.fromisoformat(f"{day}T23:30:00")
    db.session.commit()


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("", ["github.com", "google.com", "paypal"]),
        ("sort=created_at", ["paypal", "google.com", "github.com"]),
        ("sort=-probability&page_size=1", ["paypal"]),
        ("risk=high", ["paypal"]),
        ("q=GOOGLE", ["google.com"]),
        ("q=a_b", ["github.com"]),
        ("q=%25", []),
        ("from=2026-02-01&to=2026-02-10", ["google.com"]),
        ("to=2026-01-05", ["paypal"]),
        ("page=2&page_size=2", ["paypal"]),
    ],
)
def test_history_filters(client, register, query, expected):
    headers = register()
    seed_history(client, headers)
    body = client.get(f"{API}/history?{query}", headers=headers).get_json()
    assert len(body["items"]) == len(expected)
    for item, fragment in zip(body["items"], expected, strict=True):
        assert fragment in item["normalised_url"]


@pytest.mark.parametrize(
    "query", ["risk=x", "sort=id", "from=yesterday", "page=0", "page_size=999"]
)
def test_history_rejects_bad_parameters(client, register, query):
    assert client.get(f"{API}/history?{query}", headers=register()).status_code == 422


def test_export_and_stats(client, register):
    headers = register()
    seed_history(client, headers)
    export = client.get(f"{API}/history/export?format=csv&risk=high", headers=headers)
    lines = export.get_data(as_text=True).strip().splitlines()
    assert export.mimetype == "text/csv" and len(lines) == 2 and "paypal" in lines[1]

    stats = client.get(f"{API}/stats/me", headers=headers).get_json()
    assert stats["total"] == 3 and stats["by_risk"]["high"] == 1
    assert len(stats["over_time"]) == 30 and stats["over_time"][-1]["total"] == 1
    assert stats["top_warning_signs"] and stats["last_scan_at"]


def test_csv_formula_injection_is_neutralised():
    from app.services.history_service import to_csv

    row = Scan(url="=cmd()", risk_level="low", probability=0.1, created_at=datetime(2026, 1, 1))
    assert "'=cmd()" in to_csv([row])


def test_guest_rate_limit_but_users_get_more(make_app):
    app = make_app(
        RATELIMIT_ENABLED=True, GUEST_SCAN_LIMIT="2 per minute", USER_SCAN_LIMIT="4 per minute"
    )
    client = app.test_client()
    codes = [scan(client, "google.com").status_code for _ in range(3)]
    assert codes == [200, 200, 429]
    token = client.post(
        f"{API}/auth/register",
        json={"name": "A", "email": "a@example.com", "password": "Passw0rd!"},
    ).get_json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    assert scan(client, "google.com", headers).status_code == 201


def test_missing_model(make_app, tmp_path):
    client = make_app(MODEL_DIR=tmp_path).test_client()
    assert client.get(f"{API}/health").get_json()["model_loaded"] is False
    assert scan(client, "google.com").status_code == 503
