def test_database_has_test_user(client):
    # create a user via the API
    response = client.post(
        "/auth/register",
        json={
            "username": "testuser",
            "email": "test@example.com",
            "password": "testpassword123",
        },
    )
    assert response.status_code == 201

    data = response.get_json()
    assert data["username"] == "testuser"
    assert data["email"] == "test@example.com"


def test_flask_uses_temporary_database(client):
    # In the test environment, we should be able to create a user via the API
    response = client.post(
        "/auth/register",
        json={
            "username": "tempuser",
            "email": "tempuser@example.com",
            "password": "somepassword123",
        },
    )

    # If the test DB is wired correctly, this should succeed
    assert response.status_code == 201
    data = response.get_json()
    assert data["username"] == "tempuser"


def test_login_successs(client):
    # First register the user
    register_resp = client.post(
        "/auth/register",
        json={
            "username": "testuser",
            "email": "testuser@example.com",
            "password": "testpassword123",
        },
    )
    assert register_resp.status_code == 201

    # Then log in with the same credentials
    response = client.post(
        "/auth/login",
        json={
            "username": "testuser",
            "password": "testpassword123",
        },
    )
    assert response.status_code == 200
    data = response.get_json()
    assert "token" in data
    assert data["username"] == "testuser"

def test_login_invalid_password(client):
    response = client.post(
        "/auth/login",
        json={
            "username": "testuser",
            "password": "wrongpassword"
        }
    )
    assert response.status_code == 401


def test_register_success(client):
    response = client.post(
        "/auth/register",
        json={
            "username": "newuser",
            "email": "newuser@example.com",
            "password": "strongpassword123"
        }
    )
    assert response.status_code == 201
    assert response.json["username"] == "newuser"



def test_register_duplicate_username(client):
    # First registration succeeds
    first = client.post(
        "/auth/register",
        json={
            "username": "testuser",
            "email": "testuser@example.com",
            "password": "strongpassword123",
        },
    )
    assert first.status_code == 201

    # Second registration with same username (and/or email) fails
    second = client.post(
        "/auth/register",
        json={
            "username": "testuser",
            "email": "testuser@example.com",
            "password": "anotherstrongpassword123",
        },
    )
    assert second.status_code == 400
    data = second.get_json()
    assert data["error"] == "username or email already exists"



def test_register_rejects_admin_role(client):
    response = client.post(
        "/auth/register",
        json={
            "username": "hacker",
            "email": "hacker@example.com",
            "password": "strongpassword123",
            "role": "admin"
        }
    )
    assert response.status_code == 400


def test_register_short_password(client):
    response = client.post(
        "/auth/register",
        json={
            "username": "shortpass",
            "email": "shortpass@example.com",
            "password": "hello123"
        }
    )
    assert response.status_code == 400

def test_register_invalid_email(client):
    response = client.post(
        "/auth/register",
        json={
            "username": "bademail",
            "email": "not-an-email",
            "password": "strongpassword123"
        }
    )
    assert response.status_code == 400


def test_register_missing_username(client):
    response = client.post(
        "/auth/register",
        json={
            "email": "missing@example.com",
            "password": "strongpassword123"
        }
    )
    assert response.status_code == 400