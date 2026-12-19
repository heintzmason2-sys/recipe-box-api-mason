from unittest.mock import AsyncMock, MagicMock, patch


def test_login_proxy_forwards_request(client):
    mock_response = MagicMock()
    mock_response.json.return_value = {
        "id": 1,
        "username": "testuser",
        "token": "test-jwt-token",
    }
    mock_response.status_code = 200

    with patch("app.routes.gateway_routes.httpx.AsyncClient") as mock_client:
        mock_client.return_value.__aenter__.return_value.post = AsyncMock(
            return_value=mock_response
        )

        response = client.post(
            "/auth/login",
            json={
                "username": "testuser",
                "password": "testpassword123",
            },
        )

    assert response.status_code == 200
    assert response.get_json()["username"] == "testuser"
    assert response.get_json()["token"] == "test-jwt-token"

def test_me_recipes_requires_authorization(client):
    response = client.get("/auth/me/recipes")

    assert response.status_code == 401
    assert response.get_json()["error"] == "missing Authorization header"

def test_me_recipes_forwards_auth_and_internal_token(client, monkeypatch):
    import os
    from unittest.mock import AsyncMock, MagicMock, patch

    monkeypatch.setenv("INTERNAL_SERVICE_TOKEN", "test-internal-token")

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = [
        {"id": 1, "title": "Test Recipe"}
    ]

    with patch("app.routes.gateway_routes.httpx.AsyncClient") as mock_client:
        mock_client.return_value.__aenter__.return_value.get = AsyncMock(
            return_value=mock_response
        )

        response = client.get(
            "/auth/me/recipes",
            headers={"Authorization": "Bearer test-jwt-token"},
        )

        mock_get = mock_client.return_value.__aenter__.return_value.get
        call_kwargs = mock_get.call_args.kwargs

    assert response.status_code == 200
    assert response.get_json()["recipes"] == [
        {"id": 1, "title": "Test Recipe"}
    ]
    assert response.get_json()["recipes_status"] == "ok"

    assert call_kwargs["headers"]["Authorization"] == "Bearer test-jwt-token"
    assert call_kwargs["headers"]["X-Internal-Token"] == "test-internal-token"

def test_me_recipes_handles_downstream_error(client, monkeypatch):
    from unittest.mock import AsyncMock, MagicMock, patch

    monkeypatch.setenv("INTERNAL_SERVICE_TOKEN", "test-internal-token")

    mock_response = MagicMock()
    mock_response.status_code = 500

    with patch("app.routes.gateway_routes.httpx.AsyncClient") as mock_client:
        mock_client.return_value.__aenter__.return_value.get = AsyncMock(
            return_value=mock_response
        )

        response = client.get(
            "/auth/me/recipes",
            headers={"Authorization": "Bearer test-jwt-token"},
        )

    assert response.status_code == 200
    assert response.get_json()["recipes"] is None
    assert response.get_json()["recipes_status"] == "downstream_error_500"

def test_me_recipes_handles_network_error(client, monkeypatch):
    import httpx
    from unittest.mock import AsyncMock, patch

    monkeypatch.setenv("INTERNAL_SERVICE_TOKEN", "test-internal-token")

    with patch("app.routes.gateway_routes.httpx.AsyncClient") as mock_client:
        mock_client.return_value.__aenter__.return_value.get = AsyncMock(
            side_effect=httpx.ConnectError("Connection refused")
        )

        response = client.get(
            "/auth/me/recipes",
            headers={"Authorization": "Bearer test-jwt-token"},
        )

    assert response.status_code == 200
    assert response.get_json()["recipes"] is None
    assert response.get_json()["recipes_status"] == "unavailable_timeout_or_network"