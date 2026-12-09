"""Recipe Box API — BE104 course skeleton.

A working Flask + SQLite CRUD API for recipes. It stores data perfectly —
and it trusts everyone. There is no authentication and no authorization yet.
That is the point: you will add both, lesson by lesson, in Units 2 and 3.
"""

import sqlite3
from app.config import BaseConfig, DevelopmentConfig, TestingConfig, ProductionConfig
from flask import Blueprint, Flask, g, jsonify, request, current_app
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash
import os
from dotenv import load_dotenv
import jwt
from datetime import datetime, timedelta, timezone
from jwt import InvalidTokenError, ExpiredSignatureError
import re
from app.routes.auth import auth_bp
from .db import get_db, init_db

bp = Blueprint("api", __name__)

def token_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        parts = auth_header.split()

        if len(parts) != 2 or parts[0].lower() != "bearer":
            return jsonify({"error": "missing or invalid Authorization header"}), 401

        token = parts[1]

        try:
            claims = jwt.decode(
                token,
                current_app.config["JWT_SECRET"],
                algorithms=["HS256"],
            )
        except ExpiredSignatureError:
            return jsonify({"error": "token has expired"}), 401
        except InvalidTokenError:
            return jsonify({"error": "Invalid token"}), 401

        try:
            g.current_user_id = int(claims["sub"])
        except (KeyError, TypeError, ValueError):
            return jsonify({"error": "Invalid token"}), 401

        user = get_db().execute(
            "SELECT role FROM users WHERE id = ?",
            (g.current_user_id,)
        ).fetchone()

        if user is None:
            return jsonify({"error": "Invalid token"}), 401

        g.current_role = user["role"]

        if g.current_role not in ("user", "admin"):
            return jsonify({"error": "Invalid token"}), 401

        return f(*args, **kwargs)

    return wrapper

def optional_token(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")

        if not auth_header:
            g.current_user_id = None
            g.current_role = None
            return f(*args, **kwargs)

        parts = auth_header.split()
        if len(parts) != 2 or parts[0].lower() != "bearer":
            return jsonify({"error": "Invalid Authorization header"}), 401

        token = parts[1]
        try:
            claims = jwt.decode(
                token,
                current_app.config["JWT_SECRET"],
                algorithms=["HS256"],
            )
        except ExpiredSignatureError:
            return jsonify({"error": "token has expired"}), 401
        except InvalidTokenError:
            return jsonify({"error": "Invalid token"}), 401

        try:
            g.current_user_id = int(claims["sub"])
        except (KeyError, TypeError, ValueError):
            return jsonify({"error": "Invalid token"}), 401

        user = get_db().execute(
            "SELECT role FROM users WHERE id = ?",
            (g.current_user_id,)
        ).fetchone()
        if user is None:
            return jsonify({"error": "Invalid token"}), 401
        g.current_role = user["role"]
        if g.current_role not in ("user", "admin"):
            return jsonify({"error": "Invalid token"}), 401
        return f(*args, **kwargs)
    return wrapper

def hash_password(plain_password: str) -> str:
    return generate_password_hash(plain_password)

def verify_password(stored_hash: str, candidate_password: str) -> bool:
    return check_password_hash(stored_hash, candidate_password)


load_dotenv()
def create_app(config_class=DevelopmentConfig):
    app = Flask(__name__)
    app.config.from_object(config_class)
    app.config["JWT_SECRET"] = os.getenv("JWT_SECRET")
    if not app.config["JWT_SECRET"]:
        raise RuntimeError("JWT_SECRET is not configured")
    init_db(app)
    app.teardown_appcontext(close_db)
    from app.routes.recipes import recipes_bp
    app.register_blueprint(bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(recipes_bp)
    return app





def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(exception):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def recipe_to_dict(row):
    return {
        "id": row["id"],
        "title": row["title"],
        "ingredients": row["ingredients"],
        "instructions": row["instructions"],
        "is_public": bool(row["is_public"]),
    }





if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG") == "1")
