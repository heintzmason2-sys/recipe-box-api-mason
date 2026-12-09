from flask import Blueprint, jsonify, request, current_app
import re
import sqlite3
from datetime import datetime, timezone, timedelta
import jwt
from werkzeug.security import generate_password_hash, check_password_hash
from app.services.auth_services import register_user
from app.services.auth_services import authenticate_user

def hash_password(password: str) -> str:
    return generate_password_hash(password)


auth_bp = Blueprint("auth", __name__)


@auth_bp.post("/register")
def register():
    from app import get_db
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "JSON body must be an object"}), 400

    allowed_fields = {"username", "email", "password"}
    if not set(data).issubset(allowed_fields):
        return jsonify({"error": "unexpected fields in request"}), 400



    username = data.get("username")
    email = data.get("email")
    password = data.get("password")

    if not isinstance(username, str) or not username.strip():
        return jsonify({"error": "username must be a non-empty string"}), 400 

    if len(username.strip()) > 30:
        return jsonify({"error": "username cannot exceed 30 characters"}), 400

    username = username.strip()

    if not isinstance(email, str) or not email.strip():
        return jsonify({"error": "email must be a non-empty string"}), 400

    email = email.strip()

    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        return jsonify({"error": "invalid email format"}), 400

    if not isinstance(password, str) or not password.strip():
        return jsonify({"error": "password must be a non-empty string"}), 400

    if len(password) < 12:
        return jsonify({"error": "password must be at least 12 characters long"}), 400

    password_hash = hash_password(password)
    try:
        user = register_user(username, email, password)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    return jsonify(user), 201

@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Request body must be a JSON object"}), 400

    username = data.get("username")
    password = data.get("password")

    try:
        user = authenticate_user(username, password)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except LookupError:
        return jsonify({"error": "Invalid username or password"}), 401

    payload = {
        "sub": str(user["id"]),
        "username": user["username"],
        "role": user["role"],
        "exp": datetime.now(timezone.utc) + timedelta(hours=1),
    }

    token = jwt.encode(
        payload,
        current_app.config["JWT_SECRET"],
        algorithm="HS256",
    )

    return jsonify(
        {
            "id": user["id"],
            "username": user["username"],
            "token": token,
        }
    ), 200