from flask import Blueprint, jsonify, request, current_app
import re
import sqlite3
from datetime import datetime, timezone, timedelta
import jwt
from werkzeug.security import generate_password_hash, check_password_hash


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

    db = get_db()
    try:
        cur = db.execute(
            "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
            (username, email, password_hash),
        )
        db.commit()
    except sqlite3.IntegrityError:
        return jsonify({"error": "username or email already exists"}), 409

    return jsonify(
        {"id": cur.lastrowid, "username": username, "email": email}
    ), 201

@auth_bp.post("/login")
def login():
    from app import get_db
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Request body must be a JSON object"}), 400
    username = data.get("username")
    password = data.get("password")

    if not username or not password:
        return jsonify({"error": "username and password are required"}), 400

    db = get_db()

    user = db.execute(
        "SELECT id, username, password_hash, role FROM users WHERE username = ?", (username,),
    ).fetchone()

    
    if user is None or not check_password_hash(user["password_hash"], password):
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