def test_get_recipes(client):
    response = client.get("/recipes")
    assert response.status_code == 200


def test_create_recipe_without_token(client, internal_headers):
    response = client.post(
        "/recipes",
        json={
            "title": "Test Pasta",
            "ingredients": "Pasta, sauce",
            "instructions": "Cook pasta and add sauce.",
        },
        headers=internal_headers,
    )
    assert response.status_code == 401


def test_create_recipe_with_token(client, user_headers):
    response = client.post(
        "/recipes",
        json={
            "title": "Automated Test Pasta",
            "ingredients": "Pasta, tomato sauce",
            "instructions": "Cook pasta and add sauce",
        },
        headers=user_headers,
    )

    assert response.status_code == 201
    data = response.get_json()
    assert data["title"] == "Automated Test Pasta"
    assert data["ingredients"] == "Pasta, tomato sauce"

def test_get_public_recipes(client, user_headers):
    create_resp = client.post(
        "/recipes",
        json={
            "title": "Public Test Pizza",
            "ingredients": "Dough, cheese, tomato sauce",
            "instructions": "Bake at 400 degrees",
            "is_public": True,
        },
        headers=user_headers,
    )

    assert create_resp.status_code == 201

    response = client.get("/recipes")
    assert response.status_code == 200

    data = response.get_json()
    recipes = data["recipes"]

    assert any(
        recipe["title"] == "Public Test Pizza"
        for recipe in recipes
    )

def test_delete_recipe_invalidates_public_cache(client, user_headers):
    create_resp = client.post(
        "/recipes",
        json={
            "title": "Recipe To Delete",
            "ingredients": "Test ingredients",
            "instructions": "Test instructions",
            "is_public": True,
        },
        headers=user_headers,
    )

    assert create_resp.status_code == 201
    recipe_id = create_resp.get_json()["id"]

    # Populate the public recipes cache.
    first_get = client.get("/recipes")
    assert first_get.status_code == 200
    assert any(
        recipe["title"] == "Recipe To Delete"
        for recipe in first_get.get_json()["recipes"]
    )

    # Delete the recipe.
    delete_resp = client.delete(
        f"/recipes/{recipe_id}",
        headers=user_headers,
    )
    assert delete_resp.status_code == 204

    # Confirm the cached list no longer contains it.
    second_get = client.get("/recipes")
    assert second_get.status_code == 200
    assert not any(
        recipe["title"] == "Recipe To Delete"
        for recipe in second_get.get_json()["recipes"]
    )

def test_update_recipe(client, user_headers):
    create_resp = client.post(
        "/recipes",
        json={
            "title": "Original Recipe",
            "ingredients": "Original ingredients",
        },
        headers=user_headers,
    )

    assert create_resp.status_code == 201
    recipe_id = create_resp.get_json()["id"]

    update_resp = client.patch(
        f"/recipes/{recipe_id}",
        json={"title": "Updated Recipe"},
        headers=user_headers,
    )

    assert update_resp.status_code == 200
    assert update_resp.get_json()["title"] == "Updated Recipe"

def test_user_cannot_update_another_users_recipe(client, user_headers):
    owner_resp = client.post(
        "/recipes",
        json={
            "title": "Owner Recipe",
            "ingredients": "Original ingredients",
        },
        headers=user_headers,
    )

    assert owner_resp.status_code == 201
    recipe_id = owner_resp.get_json()["id"]

    # Create a different user's JWT.
    import jwt
    from datetime import datetime, timedelta, timezone

    other_token = jwt.encode(
        {
            "sub": "2",
            "username": "otheruser",
            "role": "user",
            "exp": datetime.now(timezone.utc) + timedelta(hours=1),
        },
        "test-secret-key-for-pytest-32-bytes",
        algorithm="HS256",
    )

    other_headers = {
        "X-Internal-Token": "test-internal-service-token",
        "Authorization": f"Bearer {other_token}",
    }

    update_resp = client.patch(
        f"/recipes/{recipe_id}",
        json={"title": "Unauthorized Update"},
        headers=other_headers,
    )

    assert update_resp.status_code == 403

def test_user_cannot_delete_another_users_recipe(client, user_headers, internal_headers):
    create_resp = client.post(
        "/recipes",
        json={
            "title": "Protected Recipe",
            "ingredients": "Original ingredients",
        },
        headers=user_headers,
    )

    assert create_resp.status_code == 201
    recipe_id = create_resp.get_json()["id"]

    import jwt
    from datetime import datetime, timedelta, timezone

    other_token = jwt.encode(
        {
            "sub": "2",
            "username": "otheruser",
            "role": "user",
            "exp": datetime.now(timezone.utc) + timedelta(hours=1),
        },
        "test-secret-key-for-pytest-32-bytes",
        algorithm="HS256",
    )

    other_headers = {
        "X-Internal-Token": "test-internal-service-token",
        "Authorization": f"Bearer {other_token}",
    }

    delete_resp = client.delete(
        f"/recipes/{recipe_id}",
        headers=other_headers,
    )

    assert delete_resp.status_code == 403

    # Confirm the original recipe still exists.
    get_resp = client.get(f"/recipes/{recipe_id}", headers=internal_headers)
    assert get_resp.status_code == 200

def test_update_recipe_rejects_empty_title(client, user_headers):
    create_resp = client.post(
        "/recipes",
        json={
            "title": "Valid Recipe",
            "ingredients": "Valid ingredients",
        },
        headers=user_headers,
    )

    assert create_resp.status_code == 201
    recipe_id = create_resp.get_json()["id"]

    update_resp = client.patch(
        f"/recipes/{recipe_id}",
        json={"title": "   "},
        headers=user_headers,
    )

    assert update_resp.status_code == 400
    assert update_resp.get_json()["error"] == "title must be a non-empty string"

def test_update_recipe_rejects_empty_ingredients(client, user_headers):
    create_resp = client.post(
        "/recipes",
        json={
            "title": "Valid Recipe",
            "ingredients": "Valid ingredients",
        },
        headers=user_headers,
    )

    assert create_resp.status_code == 201
    recipe_id = create_resp.get_json()["id"]

    update_resp = client.patch(
        f"/recipes/{recipe_id}",
        json={"ingredients": "   "},
        headers=user_headers,
    )

    assert update_resp.status_code == 400
    assert update_resp.get_json()["error"] == "ingredients must be a non-empty string"

def test_update_recipe_rejects_invalid_is_public(client, user_headers):
    create_resp = client.post(
        "/recipes",
        json={
            "title": "Valid Recipe",
            "ingredients": "Valid ingredients",
        },
        headers=user_headers,
    )

    assert create_resp.status_code == 201
    recipe_id = create_resp.get_json()["id"]

    update_resp = client.patch(
        f"/recipes/{recipe_id}",
        json={"is_public": "yes"},
        headers=user_headers,
    )

    assert update_resp.status_code == 400
    assert update_resp.get_json()["error"] == "is_public must be a boolean"

def test_update_recipe_rejects_unexpected_fields(client, user_headers):
    create_resp = client.post(
        "/recipes",
        json={
            "title": "Valid Recipe",
            "ingredients": "Valid ingredients",
        },
        headers=user_headers,
    )

    assert create_resp.status_code == 201
    recipe_id = create_resp.get_json()["id"]

    update_resp = client.patch(
        f"/recipes/{recipe_id}",
        json={"admin": True},
        headers=user_headers,
    )

    assert update_resp.status_code == 400
    assert update_resp.get_json()["error"] == "unexpected fields in request"