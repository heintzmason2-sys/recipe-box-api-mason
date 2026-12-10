import sqlite3
from urllib import response
import app as flask_app

def test_get_recipes(client):
    response = client.get("/recipes")
    assert response.status_code == 200


def test_database_has_test_user(client):
    # create a user via the API
    response = client.post(
        "/register",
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
        "/register",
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
        "/register",
        json={
            "username": "testuser",
            "email": "testuser@example.com",
            "password": "testpassword123",
        },
    )
    assert register_resp.status_code == 201

    # Then log in with the same credentials
    response = client.post(
        "/login",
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
        "/login",
        json={
            "username": "testuser",
            "password": "wrongpassword"
        }
    )
    assert response.status_code == 401


def test_register_success(client):
    response = client.post(
        "/register",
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
        "/register",
        json={
            "username": "testuser",
            "email": "testuser@example.com",
            "password": "strongpassword123",
        },
    )
    assert first.status_code == 201

    # Second registration with same username (and/or email) fails
    second = client.post(
        "/register",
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
        "/register",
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
        "/register",
        json={
            "username": "shortpass",
            "email": "shortpass@example.com",
            "password": "hello123"
        }
    )
    assert response.status_code == 400

def test_register_invalid_email(client):
    response = client.post(
        "/register",
        json={
            "username": "bademail",
            "email": "not-an-email",
            "password": "strongpassword123"
        }
    )
    assert response.status_code == 400


def test_register_missing_username(client):
    response = client.post(
        "/register",
        json={
            "email": "missing@example.com",
            "password": "strongpassword123"
        }
    )
    assert response.status_code == 400

def test_create_recipe_without_token(client):
    response = client.post(
        "/recipes",
        json={
            "title": "Test Pasta",
            "ingredients": "Pasta, sauce",
            "instructions": "Cook pasta and add sauce."
        }
    )
    assert response.status_code == 401

def test_create_recipe_with_token(client):
    # Register the user
    register_resp = client.post(
        "/register",
        json={
            "username": "testuser",
            "email": "testuser@example.com",
            "password": "testpassword123",
        },
    )
    assert register_resp.status_code == 201

    # Log in to get a token
    login_resp = client.post(
        "/login",
        json={
            "username": "testuser",
            "password": "testpassword123",
        },
    )
    assert login_resp.status_code == 200
    login_data = login_resp.get_json()
    token = login_data["token"]

    headers = {"Authorization": f"Bearer {token}"}

    # Create a recipe
    response = client.post(
        "/recipes",
        json={
            "title": "Automated Test Pasta",
            "ingredients": "Pasta, tomato sauce",
            "instructions": "Cook pasta and add sauce",
        },
        headers=headers,
    )

    assert response.status_code == 201
    data = response.get_json()
    assert data["title"] == "Automated Test Pasta"
    assert data["ingredients"] == "Pasta, tomato sauce"


def test_get_public_recipes(client):
    # Create a user and log in to get a token
    register_resp = client.post(
        "/register",
        json={
            "username": "publicuser",
            "email": "publicuser@example.com",
            "password": "publicpassword123",
        },
    )
    assert register_resp.status_code == 201

    login_resp = client.post(
        "/login",
        json={
            "username": "publicuser",
            "password": "publicpassword123",
        },
    )
    assert login_resp.status_code == 200
    token = login_resp.get_json()["token"]

    headers = {"Authorization": f"Bearer {token}"}

    # Create a public recipe through the API
    create_resp = client.post(
        "/recipes",
        json={
            "title": "Public Test Pizza",
            "ingredients": "Dough, cheese, tomato sauce",
            "instructions": "Bake at 400 degrees",
            "is_public": True,
        },
        headers=headers,
    )
    assert create_resp.status_code == 201

    # Now GET /recipes and check that recipe is present
    response = client.get("/recipes", headers=headers)
    assert response.status_code == 200
    recipes = response.get_json()
    assert any(r["title"] == "Public Test Pizza" for r in recipes)