import os
import tempfile
import jwt
import pytest
from datetime import datetime, timedelta, timezone
from app.config import TestingConfig
from recipes_service.app import create_app
from recipes_service.extensions import db


@pytest.fixture
def app(monkeypatch):
    temp_db = tempfile.NamedTemporaryFile(delete=False)
    temp_db.close()

    monkeypatch.setenv("JWT_SECRET", "test-secret-key-for-pytest-32-bytes")
    monkeypatch.setenv("INTERNAL_SERVICE_TOKEN", "test-internal-service-token")

    class TemporaryRecipesConfig(TestingConfig):
        DATABASE = temp_db.name

    app = create_app(TemporaryRecipesConfig)

    with app.app_context():
        db.create_all()

    yield app

    with app.app_context():
        db.drop_all()

    os.unlink(temp_db.name)


@pytest.fixture
def client(app):
    with app.test_client() as client:
        yield client


@pytest.fixture
def internal_headers():
    return {
        "X-Internal-Token": "test-internal-service-token"
    }

@pytest.fixture
def user_headers(internal_headers):
    token = jwt.encode(
        {
            "sub": "1",
            "username": "testuser",
            "role": "user",
            "exp": datetime.now(timezone.utc) + timedelta(hours=1),
        },
        "test-secret-key-for-pytest-32-bytes",
        algorithm="HS256",
    )

    return {
        **internal_headers,
        "Authorization": f"Bearer {token}",
    }