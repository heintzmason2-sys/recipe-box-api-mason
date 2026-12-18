import os
import tempfile

import pytest

from app.config import TestingConfig
from users_service import create_app
from users_service.extensions import db


@pytest.fixture
def app(monkeypatch):
    temp_db = tempfile.NamedTemporaryFile(delete=False)
    temp_db.close()

    monkeypatch.setenv("JWT_SECRET", "test-secret-key-for-pytest-32-bytes")

    class TemporaryUsersConfig(TestingConfig):
        DATABASE = temp_db.name

    app = create_app(TemporaryUsersConfig)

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