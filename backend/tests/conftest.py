import pytest
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline

from app import create_app
from app.extensions import db
from app.ml import train as t
from app.ml.make_sample_data import generate


@pytest.fixture(scope="session")
def model_dir(tmp_path_factory):
    """A small real model, trained once for the whole test run."""
    root = tmp_path_factory.mktemp("model")
    generate(root / "data.csv", per_class=250)
    grid = {
        "random_forest": (
            Pipeline([("model", RandomForestClassifier(n_estimators=40, random_state=42))]),
            {"model__max_depth": [None]},
        )
    }
    t.train(root / "data.csv", root / "artifacts", grids=grid, folds=3)
    return root / "artifacts"


@pytest.fixture
def make_app(model_dir):
    created = []

    def factory(**overrides):
        app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "test-secret-key-that-is-long-enough-123",
                "JWT_SECRET_KEY": "test-jwt-key-that-is-long-enough-12345",
                "SQLALCHEMY_DATABASE_URI": "sqlite://",
                "SQLALCHEMY_ENGINE_OPTIONS": {},
                "MODEL_DIR": model_dir,
                "JWT_COOKIE_SECURE": False,
                "RATELIMIT_ENABLED": False,
                "AGE_LOOKUP": lambda _domain: -1,
                **overrides,
            }
        )
        context = app.app_context()
        context.push()
        db.create_all()
        created.append(context)
        return app

    yield factory
    for context in reversed(created):
        db.session.remove()
        db.drop_all()
        context.pop()


@pytest.fixture
def app(make_app):
    return make_app()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def register(client):
    def _register(email="user@example.com", password="Passw0rd!", role="user"):
        from sqlalchemy import select

        from app.models import User

        response = client.post(
            "/api/v1/auth/register",
            json={"name": "Test User", "email": email, "password": password},
        )
        assert response.status_code == 201, response.get_json()
        if role != "user":
            user = db.session.scalar(select(User).where(User.email == email))
            user.role = role
            db.session.commit()
        return {"Authorization": f"Bearer {response.get_json()['access_token']}"}

    return _register
