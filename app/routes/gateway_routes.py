import os
import httpx
from flask import Blueprint, request, jsonify, current_app

gateway_auth_bp = Blueprint("gateway_auth", __name__, url_prefix="/auth")

@gateway_auth_bp.post("/login")
async def login_proxy():
    data = request.get_json(silent=True) or {}
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            "http://localhost:5001/auth/login",
            json=data,
        )
    return resp.json(), resp.status_code

@gateway_auth_bp.get("/me/recipes")
async def me_recipes():
    auth_header = request.headers.get("Authorization")
    if not auth_header:
        return {"error": "missing Authorization header"}, 401

    internal_token = os.environ.get("INTERNAL_SERVICE_TOKEN")
    if not internal_token:
        return {"error": "gateway misconfigured: missing internal token"}, 500

    headers = {
        "Authorization": auth_header,
        "X-Internal-Token": internal_token,
    }

    try:
        async with httpx.AsyncClient(timeout=1.0) as client:
            resp = await client.get(
                "http://localhost:5002/recipes",
                headers=headers,
            )
        # if recipes responds but with an error code, mark that too
        if resp.status_code >= 400:
            return {
                "recipes": None,
                "recipes_status": f"downstream_error_{resp.status_code}",
            }, 200

        return {
            "recipes": resp.json(),
            "recipes_status": "ok",
        }, 200

    except httpx.RequestError:
        # timeout, connection refused, DNS, etc.
        return {
            "recipes": None,
            "recipes_status": "unavailable_timeout_or_network",
        }, 200