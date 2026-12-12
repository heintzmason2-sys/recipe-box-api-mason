from flask import Blueprint, jsonify, request, current_app
import re
from datetime import datetime, timezone, timedelta
import jwt
from werkzeug.security import generate_password_hash, check_password_hash
from app.services.auth_services import authenticate_user
from app.models import User
from sqlalchemy.exc import IntegrityError
from app.extensions import db, limiter

def hash_password(password: str) -> str:
    return generate_password_hash(password)


auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.post("/register")
@limiter.limit("3 per minute")
def register():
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
        new_user = User(
            username=username,
            email=email,
            password_hash=password_hash,
        )
        db.session.add(new_user)
        db.session.commit()
    except IntegrityError:
        return jsonify({"error": "username or email already exists"}), 400
    return jsonify(
        {
            "id": new_user.id,
            "username": new_user.username,
            "email": new_user.email,
        }
    ), 201

@auth_bp.post("/login")
@limiter.limit("5 per minute")
def login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Request body must be a JSON object"}), 400

    username = data.get("username")
    password = data.get("password")

    if not isinstance(username, str) or not isinstance(password, str):
        return jsonify({"error": "Invalid username or password"}), 401
    user = User.query.filter_by(username=username).first()

    if user is None:
        return jsonify({"error": "Invalid username or password"}), 401

    if not check_password_hash(user.password_hash, password):
        return jsonify({"error": "Invalid username or password"}), 401

    payload = {
        "sub": str(user.id),
        "username": user.username,
        "role": user.role,
        "exp": datetime.now(timezone.utc) + timedelta(hours=1),
    }

    token = jwt.encode(
        payload,
        current_app.config["JWT_SECRET"],
        algorithm="HS256",
    )

    return jsonify(
        {
            "id": user.id,
            "username": user.username,
            "token": token,
        }
    ), 200