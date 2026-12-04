import sqlite3
from urllib import response
import app as flask_app
from tests.conftest import test_db

def test_get_recipes(client):
    response = client.get("/recipes")
    assert response.status_code == 200


def test_database_has_test_user(test_db):
    connection = sqlite3.connect(test_db)

    user = connection.execute(
        "SELECT username FROM users WHERE username = ?",
        ("testuser",)
    ).fetchone()

    connection.close()
    assert user is not None
    assert user[0] == "testuser"


def test_flask_uses_temporary_database(test_db, client):
    assert flask_app.DATABASE == test_db


def test_login_successs(client):
    response = client.post(
        "/login",
        json={
            "username": "testuser",
            "password": "testpassword123"
        }
    )
    assert response.status_code == 200
    assert "token" in response.json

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
    response = client.post(
        "/register",
        json={
            "username": "testuser",
            "email": "another@example.com",
            "password": "strongpassword123"
        }
    )
    assert response.status_code == 409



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

def test_create_recipe_with_token(client, test_db):
    # Step 1: Log in
    login_response = client.post(
        "/login",
        json={
            "username": "testuser",
            "password": "testpassword123"
        }
    )

    # Step 2: Extract JWT and user ID
    token = login_response.json["token"]
    user_id = login_response.json["id"]

    # Step 3: Create authorization headers
    headers = {"Authorization": f"Bearer {token}"}

    # Step 4: Create a recipe
    response = client.post(
        "/recipes",
        json={
            "title": "Automated Test Pasta",
            "ingredients": "Pasta, tomato sauce",
            "instructions": "Cook pasta and add sauce"
        },
        headers=headers
    )

    # Step 5: Verify successful creation
    assert response.status_code == 201

    # Step 6: Connect to temporary database
    connection = sqlite3.connect(test_db)

    recipe = connection.execute(
        "SELECT owner_id FROM recipes WHERE title = ?",
        ("Automated Test Pasta",)
    ).fetchone()

    connection.close()

    # Step 7: Verify ownership
    assert recipe is not None
    assert recipe[0] == user_id


def test_get_public_recipes(client, test_db):
    connection = sqlite3.connect(test_db)
    connection.execute(
        """
        INSERT INTO recipes (title, ingredients, instructions, is_public)
        VALUES (?, ?, ?, ?)
        """,
        ("Public Test Pizza", "Dough, cheese, tomato sauce", "Bake at 400 degrees", 1)
    )
    connection.commit()
    connection.close()
    response = client.get("/recipes")
    assert response.status_code == 200
    assert any(
        recipe["title"] == "Public Test Pizza"
        for recipe in response.json
    )