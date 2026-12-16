from flask import Flask, request
import os
import jwt
app = Flask(__name__)

INTERNAL_SERVICE_TOKEN = os.environ["INTERNAL_SERVICE_TOKEN"]
JWT_SECRET = os.environ["JWT_SECRET"]

def verify_user_token(raw_header: str):
    if not raw_header.startswith("Bearer "):
        raise ValueError("bad format")
    token = raw_header.removeprefix("Bearer ").strip()
    if not token:
        raise ValueError("empty token")
    payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    return payload

@app.get("/health")
def health():
    return {"status": "recipes ok"}

@app.get("/recipes")
def list_recipes():
    auth_header = request.headers.get("Authorization")
    internal_token = request.headers.get("X-Internal-Token")
    if not auth_header or not internal_token:
        return {"error": "missing credentials"}, 401

    if internal_token != INTERNAL_SERVICE_TOKEN:
        return {"error": "invalid internal token"}, 401
    try:
        user_payload = verify_user_token(auth_header)
    except Exception:
        return {"error": "invalid user token"}, 401
    return [{"id": 1, "title": "test recipe"}]