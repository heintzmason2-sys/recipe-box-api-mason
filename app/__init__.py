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
    app.teardown_appcontext(close_db)
    app.register_blueprint(bp)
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


@bp.get("/")
def hello():
    return jsonify({"message": "Recipe Box API", "recipes": "/recipes"})


@bp.get("/recipes")
def list_recipes():
    rows = get_db().execute("SELECT * FROM recipes WHERE is_public = 1 ORDER BY id").fetchall()
    return jsonify([recipe_to_dict(r) for r in rows])


@bp.get("/recipes/<int:recipe_id>")
@optional_token
def get_recipe(recipe_id):
    row = get_db().execute(
        "SELECT * FROM recipes WHERE id = ?", (recipe_id,)
    ).fetchone()
    if row is None:
        return jsonify({"error": "recipe not found"}), 404
    if (
        row["is_public"] != 1
        and row["owner_id"] != g.current_user_id
        and g.current_role != "admin"
    ):
        return jsonify({"error": "recipe not found"}), 404
    return jsonify(recipe_to_dict(row))

@bp.get("/my-recipes")
@token_required
def my_recipes():
    user_id = g.current_user_id
    rows = get_db().execute(
        "SELECT * FROM recipes WHERE owner_id = ? ORDER BY id",
        (user_id,)
    ).fetchall()
    return jsonify([recipe_to_dict(row) for row in rows])


@bp.post("/recipes")
@token_required
def create_recipe():
    
    user_id = g.current_user_id

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "JSON body must be an object"}), 400

    allowed_fields = {"title", "ingredients", "instructions", "is_public"}
    if not set(data).issubset(allowed_fields):
        return jsonify({"error": "unexpected fields in request"}), 400

    if not isinstance(data.get("title"), str) or not data["title"].strip():
        return jsonify({"error": "title must be a non-empty string"}), 400
   

    if not isinstance(data.get("ingredients"), str) or not data["ingredients"].strip():
        return jsonify({"error": "ingredients must be a non-empty string"}), 400

    if "instructions" in data and not isinstance(data["instructions"], str):
        return jsonify({"error": "instructions must be a string"}), 400

    if "is_public" in data and not isinstance(data["is_public"], bool):
        return jsonify({"error": "is_public must be a boolean"}), 400

   

    db = get_db()
    try:
        cur = db.execute(
            "INSERT INTO recipes (title, ingredients, instructions, is_public, owner_id) "
            "VALUES (?, ?, ?, ?, ?)",
            (
                data["title"],
                data["ingredients"],
                data.get("instructions", ""),
                1 if data.get("is_public", True) else 0,
                user_id,
            ),
        )
        db.commit()
    except sqlite3.IntegrityError:
        return jsonify({"error": "a recipe with that title already exists"}), 409

    row = db.execute(
        "SELECT * FROM recipes WHERE id = ?", (cur.lastrowid,)
    ).fetchone()
    return jsonify(recipe_to_dict(row)), 201


@bp.patch("/recipes/<int:recipe_id>")
@token_required
def update_recipe(recipe_id):
    # ✅ use identity from the decorator
    user_id = g.current_user_id
    role = g.current_role

    db = get_db()

    recipe = db.execute(
        "SELECT * FROM recipes WHERE id =?", (recipe_id,)
    ).fetchone()

    if recipe is None:
        return jsonify({"error": "recipe not found"}), 404
    
    if recipe["owner_id"] != user_id and role != "admin":
        return jsonify({"error": "forbidden"}), 403

    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "a JSON body is required"}), 400
    if not isinstance(data, dict):
        return jsonify({"error": "a JSON object is required"}), 400
    
    fields, values = [], []

    for column in ("title", "ingredients", "instructions"):
        if column in data:
            if column == "title":
                if not isinstance(data[column], str) or not data[column].strip():
                    return jsonify({"error": "title must be a non-empty string"}), 400
            elif column == "ingredients":
                if not isinstance(data[column], str) or not data[column].strip():
                    return jsonify({"error": "ingredients must be a non-empty string"}), 400
            elif column == "instructions":
                if not isinstance(data[column], str):
                    return jsonify({"error": "instructions must be a string"}), 400
            fields.append(f"{column} = ?")
            values.append(data[column])

    if "is_public" in data:
        if not isinstance(data["is_public"], bool):
            return jsonify({"error": "is_public must be a boolean"}), 400
        fields.append("is_public = ?")
        values.append(1 if data["is_public"] else 0)

    if not fields:
        return jsonify({"error": "nothing to update"}), 400
    values.append(recipe_id)

    try:
        cur = db.execute(
            f"UPDATE recipes SET {', '.join(fields)} WHERE id = ?", values
        )
        db.commit()
    except sqlite3.IntegrityError:
        return jsonify({"error": "a recipe with that title already exists"}), 409
    row = db.execute(
        "SELECT * FROM recipes WHERE id = ?", (recipe_id,)
    ).fetchone()
    return jsonify(recipe_to_dict(row))


@bp.delete("/recipes/<int:recipe_id>")
@token_required
def delete_recipe(recipe_id):
    # ✅ use identity from the decorator
    user_id = g.current_user_id
    role = g.current_role

    db = get_db()

    recipe = db.execute(
        "SELECT * FROM recipes WHERE id = ?", (recipe_id,)
    ).fetchone()

    if recipe is None:
        return jsonify({"error": "recipe not found"}), 404

    if recipe["owner_id"] != user_id and role != "admin":
        return jsonify({"error": "forbidden"}), 403

    cur = db.execute("DELETE FROM recipes WHERE id = ?", (recipe_id,))
    db.commit()
    if cur.rowcount == 0:
        return jsonify({"error": "recipe not found"}), 404
    return "", 204

@bp.post("/register")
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

@bp.post("/login")
def login():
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

if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG") == "1")
