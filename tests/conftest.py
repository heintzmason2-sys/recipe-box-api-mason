import pytest
import tempfile
import os
import sqlite3
from init_db import SCHEMA
import app as flask_app
from werkzeug.security import generate_password_hash

@pytest.fixture
def test_db(monkeypatch):
    temp_db = tempfile.NamedTemporaryFile(delete=False)
    temp_db.close()

    connection = sqlite3.connect(temp_db.name)
    connection.executescript(SCHEMA)
    connection.execute(
        """
        INSERT INTO users (username, email, password_hash)
        VALUES (?, ?, ?)
        """,
        ("testuser", "test@emaple.com", generate_password_hash("testpassword123"))
    )
    connection.commit()
    connection.close()
    monkeypatch.setattr(flask_app, "DATABASE", temp_db.name)
    yield temp_db.name

    os.unlink(temp_db.name)

@pytest.fixture
def client(test_db):
    flask_app.app.config.update(TESTING=True)
    with flask_app.app.test_client() as client:
        yield client


