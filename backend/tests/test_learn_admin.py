from app.extensions import db
from app.models import ModelVersion, Scan, User
from app.seed import seed_database

API = "/api/v1"


def test_seed_is_idempotent_and_learn_endpoints(client, monkeypatch):
    monkeypatch.setenv("ADMIN_PASSWORD", "Adm1n-password")
    monkeypatch.setenv("DEMO_PASSWORD", "Dem0-password")
    seed_database()
    seed_database()
    assert db.session.query(User).count() == 2
    assert db.session.query(Scan).count() == 15
    assert db.session.query(ModelVersion).count() == 1

    lessons = client.get(f"{API}/learn/lessons").get_json()["items"]
    assert len(lessons) == 5
    one = client.get(f"{API}/learn/lessons/{lessons[0]['slug']}").get_json()
    assert one["content"]
    assert client.get(f"{API}/learn/lessons/nope").status_code == 404

    questions = client.get(f"{API}/learn/quiz").get_json()["questions"]
    assert len(questions) == 10 and set(questions[0]) == {"id", "url"}
    answers = [{"question_id": q["id"], "answer": "phishing"} for q in questions]
    result = client.post(f"{API}/learn/quiz/submit", json={"answers": answers}).get_json()
    assert result["score"] == 5 and result["results"][0]["explanation"]
    unknown = {"answers": [{"question_id": 999, "answer": "phishing"}]}
    assert client.post(f"{API}/learn/quiz/submit", json=unknown).status_code == 422


def test_seed_without_passwords_creates_no_accounts(app, monkeypatch):
    monkeypatch.delenv("ADMIN_PASSWORD", raising=False)
    monkeypatch.delenv("DEMO_PASSWORD", raising=False)
    result = app.test_cli_runner().invoke(args=["seed"])
    assert result.exit_code == 0 and "Seed complete" in result.output
    assert db.session.query(User).count() == 0


def test_admin_endpoints(client, register):
    user = register()
    admin = register("admin@example.com", role="admin")
    for path in ("overview", "model", "feedback"):
        assert client.get(f"{API}/admin/{path}", headers=user).status_code == 403

    scan_id = client.post(f"{API}/scans", json={"url": "google.com"}, headers=user).get_json()["id"]
    client.post(f"{API}/scans/{scan_id}/feedback", json={"is_correct": False}, headers=user)

    overview = client.get(f"{API}/admin/overview", headers=admin).get_json()
    assert overview["total_users"] == 2 and overview["total_scans"] == 1
    assert overview["feedback_disagreement_rate"] == 1.0

    model = client.get(f"{API}/admin/model", headers=admin).get_json()
    assert model["current"]["algorithm"] == "random_forest"
    assert model["metrics"]["models"]["random_forest"]["f1"] > 0.5

    items = client.get(f"{API}/admin/feedback", headers=admin).get_json()["items"]
    assert items[0]["user_email"] == "user@example.com"
