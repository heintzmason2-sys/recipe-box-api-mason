import os
import tempfile

import pytest
from app import create_app
from app.config import TestingConfig
from app.extensions import db


@pytest.fixture
def app():
    # create a temporary sqlite file
    temp_db = tempfile.NamedTemporaryFile(delete=False)
    temp_db.close()

    # build the app with testing config
    app = create_app(TestingConfig)
    app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{temp_db.name}"
    app.config["TESTING"] = True

    with app.app_context():
        db.drop_all()
        db.create_all()

    yield app

    os.unlink(temp_db.name)


@pytest.fixture
def client(app):
    with app.test_client() as client:
        yield client