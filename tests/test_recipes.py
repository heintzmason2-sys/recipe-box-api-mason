import sqlite3
from urllib import response
import app as flask_app

def test_get_recipes(client):
    response = client.get("/recipes")
    assert response.status_code == 200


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
        "/auth/register",
        json={
            "username": "testuser",
            "email": "testuser@example.com",
            "password": "testpassword123",
        },
    )
    assert register_resp.status_code == 201

    # Log in to get a token
    login_resp = client.post(
        "/auth/login",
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
        "/auth/register",
        json={
            "username": "publicuser",
            "email": "publicuser@example.com",
            "password": "publicpassword123",
        },
    )
    assert register_resp.status_code == 201

    login_resp = client.post(
        "/auth/login",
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
    data = response.get_json()
    recipes = data["recipes"]
    assert any(r["title"] == "Public Test Pizza" for r in recipes)

def test_delete_recipe_invalidates_public_cache(client):
    # Register a user
    client.post(
        "/auth/register",
        json={
            "username": "deleteuser",
            "email": "deleteuser@example.com",
            "password": "deletepassword123",
        },
    )

    # Log in
    login_resp = client.post(
        "/auth/login",
        json={
            "username": "deleteuser",
            "password": "deletepassword123",
        },
    )
    assert login_resp.status_code == 200

    token = login_resp.get_json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create a public recipe
    create_resp = client.post(
        "/recipes",
        json={
            "title": "Recipe To Delete",
            "ingredients": "Test ingredients",
            "instructions": "Test instructions",
            "is_public": True,
        },
        headers=headers,
    )
    assert create_resp.status_code == 201

    recipe_id = create_resp.get_json()["id"]

    # Populate the public recipes cache
    first_get = client.get("/recipes")
    assert first_get.status_code == 200
    assert any(
        recipe["title"] == "Recipe To Delete"
        for recipe in first_get.get_json()["recipes"]
    )

    # Delete the recipe
    delete_resp = client.delete(
        f"/recipes/{recipe_id}",
        headers=headers,
    )
    assert delete_resp.status_code == 204

    # Confirm the cached list no longer contains it
    second_get = client.get("/recipes")
    assert second_get.status_code == 200
    assert not any(
        recipe["title"] == "Recipe To Delete"
        for recipe in second_get.get_json()["recipes"]
    )

def test_update_recipe(client):
    # Register a user
    client.post(
        "/auth/register",
        json={
            "username": "updateuser",
            "email": "updateuser@example.com",
            "password": "updatepassword123",
        },
    )

    # Log in
    login_resp = client.post(
        "/auth/login",
        json={
            "username": "updateuser",
            "password": "updatepassword123",
        },
    )
    assert login_resp.status_code == 200

    token = login_resp.get_json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create a recipe
    create_resp = client.post(
        "/recipes",
        json={
            "title": "Original Recipe",
            "ingredients": "Original ingredients",
        },
        headers=headers,
    )
    assert create_resp.status_code == 201

    recipe_id = create_resp.get_json()["id"]

    # Update the recipe
    update_resp = client.patch(
        f"/recipes/{recipe_id}",
        json={"title": "Updated Recipe"},
        headers=headers,
    )

    assert update_resp.status_code == 200
    assert update_resp.get_json()["title"] == "Updated Recipe"

def test_user_cannot_update_another_users_recipe(client):
    # Register User A
    client.post(
        "/auth/register",
        json={
            "username": "owner",
            "email": "owner@example.com",
            "password": "ownerpassword123",
        },
    )

    # Log in User A
    owner_login = client.post(
        "/auth/login",
        json={
            "username": "owner",
            "password": "ownerpassword123",
        },
    )
    owner_token = owner_login.get_json()["token"]
    owner_headers = {"Authorization": f"Bearer {owner_token}"}

    # User A creates a recipe
    create_resp = client.post(
        "/recipes",
        json={
            "title": "Owner Recipe",
            "ingredients": "Original ingredients",
        },
        headers=owner_headers,
    )
    assert create_resp.status_code == 201
    recipe_id = create_resp.get_json()["id"]

    # Register User B
    client.post(
        "/auth/register",
        json={
            "username": "otheruser",
            "email": "otheruser@example.com",
            "password": "otherpassword123",
        },
    )

    # Log in User B
    other_login = client.post(
        "/auth/login",
        json={
            "username": "otheruser",
            "password": "otherpassword123",
        },
    )
    other_token = other_login.get_json()["token"]
    other_headers = {"Authorization": f"Bearer {other_token}"}

    # User B attempts to update User A's recipe
    update_resp = client.patch(
        f"/recipes/{recipe_id}",
        json={"title": "Unauthorized Update"},
        headers=other_headers,
    )

    assert update_resp.status_code == 403

def test_user_cannot_delete_another_users_recipe(client):
    # Register User A
    client.post(
        "/auth/register",
        json={
            "username": "deleteowner",
            "email": "deleteowner@example.com",
            "password": "ownerpassword123",
        },
    )

    # Log in User A
    owner_login = client.post(
        "/auth/login",
        json={
            "username": "deleteowner",
            "password": "ownerpassword123",
        },
    )
    owner_headers = {
        "Authorization": f"Bearer {owner_login.get_json()['token']}"
    }

    # User A creates a recipe
    create_resp = client.post(
        "/recipes",
        json={
            "title": "Protected Recipe",
            "ingredients": "Original ingredients",
        },
        headers=owner_headers,
    )
    assert create_resp.status_code == 201
    recipe_id = create_resp.get_json()["id"]

    # Register User B
    client.post(
        "/auth/register",
        json={
            "username": "deleteother",
            "email": "deleteother@example.com",
            "password": "otherpassword123",
        },
    )

    # Log in User B
    other_login = client.post(
        "/auth/login",
        json={
            "username": "deleteother",
            "password": "otherpassword123",
        },
    )
    other_headers = {
        "Authorization": f"Bearer {other_login.get_json()['token']}"
    }

    # User B attempts to delete User A's recipe
    delete_resp = client.delete(
        f"/recipes/{recipe_id}",
        headers=other_headers,
    )

    assert delete_resp.status_code == 403

    # Confirm the recipe still exists
    get_resp = client.get(f"/recipes/{recipe_id}")
    assert get_resp.status_code == 200


def test_update_recipe_rejects_empty_title(client):
    # Register a user
    client.post(
        "/auth/register",
        json={
            "username": "invalidupdate",
            "email": "invalidupdate@example.com",
            "password": "password12345",
        },
    )

    # Log in
    login_resp = client.post(
        "/auth/login",
        json={
            "username": "invalidupdate",
            "password": "password12345",
        },
    )
    token = login_resp.get_json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create a recipe
    create_resp = client.post(
        "/recipes",
        json={
            "title": "Valid Recipe",
            "ingredients": "Valid ingredients",
        },
        headers=headers,
    )
    recipe_id = create_resp.get_json()["id"]

    # Attempt update with an empty title
    update_resp = client.patch(
        f"/recipes/{recipe_id}",
        json={"title": "   "},
        headers=headers,
    )

    assert update_resp.status_code == 400
    assert update_resp.get_json()["error"] == "title must be a non-empty string"

def test_update_recipe_rejects_empty_ingredients(client):
    client.post(
        "/auth/register",
        json={
            "username": "invalidingredients",
            "email": "invalidingredients@example.com",
            "password": "password12345",
        },
    )

    login_resp = client.post(
        "/auth/login",
        json={
            "username": "invalidingredients",
            "password": "password12345",
        },
    )
    headers = {
        "Authorization": f"Bearer {login_resp.get_json()['token']}"
    }

    create_resp = client.post(
        "/recipes",
        json={
            "title": "Valid Recipe",
            "ingredients": "Valid ingredients",
        },
        headers=headers,
    )
    recipe_id = create_resp.get_json()["id"]

    update_resp = client.patch(
        f"/recipes/{recipe_id}",
        json={"ingredients": "   "},
        headers=headers,
    )

    assert update_resp.status_code == 400
    assert update_resp.get_json()["error"] == "ingredients must be a non-empty string"


def test_update_recipe_rejects_invalid_is_public(client):
    client.post(
        "/auth/register",
        json={
            "username": "invalidpublic",
            "email": "invalidpublic@example.com",
            "password": "password12345",
        },
    )

    login_resp = client.post(
        "/auth/login",
        json={
            "username": "invalidpublic",
            "password": "password12345",
        },
    )
    headers = {
        "Authorization": f"Bearer {login_resp.get_json()['token']}"
    }

    create_resp = client.post(
        "/recipes",
        json={
            "title": "Valid Recipe",
            "ingredients": "Valid ingredients",
        },
        headers=headers,
    )
    recipe_id = create_resp.get_json()["id"]

    update_resp = client.patch(
        f"/recipes/{recipe_id}",
        json={"is_public": "yes"},
        headers=headers,
    )

    assert update_resp.status_code == 400
    assert update_resp.get_json()["error"] == "is_public must be a boolean"

def test_update_recipe_rejects_unexpected_fields(client):
    client.post(
        "/auth/register",
        json={
            "username": "unexpecteduser",
            "email": "unexpecteduser@example.com",
            "password": "password12345",
        },
    )

    login_resp = client.post(
        "/auth/login",
        json={
            "username": "unexpecteduser",
            "password": "password12345",
        },
    )
    headers = {
        "Authorization": f"Bearer {login_resp.get_json()['token']}"
    }

    create_resp = client.post(
        "/recipes",
        json={
            "title": "Valid Recipe",
            "ingredients": "Valid ingredients",
        },
        headers=headers,
    )
    recipe_id = create_resp.get_json()["id"]

    update_resp = client.patch(
        f"/recipes/{recipe_id}",
        json={"admin": True},
        headers=headers,
    )

    assert update_resp.status_code == 400
    assert update_resp.get_json()["error"] == "unexpected fields in request"