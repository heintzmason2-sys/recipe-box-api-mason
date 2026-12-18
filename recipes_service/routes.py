from functools import wraps
from flask import Blueprint, jsonify, request, g, current_app
from sqlalchemy.exc import IntegrityError
import jwt
from recipes_service.extensions import db, cache, limiter
from recipes_service.models import Recipe
from recipes_service.serializers import recipe_to_dict
from recipes_service.services import (
    can_view_recipe,
    list_recipes_for_user,
    list_public_recipes_orm,
    list_recipe_by_id_orm,
    validate_recipe_payload,
    can_manage_recipe,
    update_recipe_tags,
)

recipes_bp = Blueprint("recipes", __name__)
def verify_user_token(raw_header: str):
    if not raw_header.startswith("Bearer "):
        raise ValueError("bad format")

    token = raw_header.removeprefix("Bearer ").strip()

    if not token:
        raise ValueError("empty token")

    payload = jwt.decode(
        token,
        current_app.config["JWT_SECRET"],
        algorithms=["HS256"]
    )

    return payload

def token_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        internal_token = request.headers.get("X-Internal-Token")
        expected_token = current_app.config["INTERNAL_SERVICE_TOKEN"]

        if internal_token != expected_token:
            return jsonify({"error": "invalid internal token"}), 401

        auth_header = request.headers.get("Authorization", "")

        try:
            claims = verify_user_token(auth_header)
            g.current_user_id = int(claims["sub"])
            g.current_role = claims["role"]
        except Exception:
            return jsonify({"error": "Invalid token"}), 401

        if g.current_role not in ("user", "admin"):
            return jsonify({"error": "Invalid token"}), 401

        return f(*args, **kwargs)

    return wrapper

def optional_token(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        internal_token = request.headers.get("X-Internal-Token")
        expected_token = current_app.config["INTERNAL_SERVICE_TOKEN"]

        if internal_token != expected_token:
            return jsonify({"error": "invalid internal token"}), 401

        auth_header = request.headers.get("Authorization", "")

        if not auth_header:
            g.current_user_id = None
            g.current_role = None
            return f(*args, **kwargs)

        try:
            claims = verify_user_token(auth_header)
            g.current_user_id = int(claims["sub"])
            g.current_role = claims["role"]
        except Exception:
            return jsonify({"error": "Invalid token"}), 401

        if g.current_role not in ("user", "admin"):
            return jsonify({"error": "Invalid token"}), 401

        return f(*args, **kwargs)

    return wrapper

@recipes_bp.get("/recipes")
@cache.cached(timeout=30)
def list_recipes():
    rows = list_public_recipes_orm()

    return jsonify({
        "marker": "fresh-from-view",
        "recipes": [recipe_to_dict(recipe) for recipe in rows]
    })

@recipes_bp.get("/recipes/<int:recipe_id>")
@optional_token
def get_recipe(recipe_id):
    row = list_recipe_by_id_orm(recipe_id)

    if row is None:
        return jsonify({"error": "recipe not found"}), 404

    user = None

    if g.get("current_user_id") is not None:
        user = {
            "id": g.current_user_id,
            "role": g.current_role
        }

    if not can_view_recipe(row, user):
        return jsonify({"error": "recipe not found"}), 404

    return jsonify(recipe_to_dict(row))

@recipes_bp.get("/my-recipes")
@token_required
def my_recipes():
    user_id = g.current_user_id
    rows = list_recipes_for_user(user_id)

    return jsonify([
        recipe_to_dict(row) for row in rows
    ]), 200

@recipes_bp.post("/recipes")
@token_required
def create_recipe():
    user_id = g.current_user_id

    data = request.get_json(silent=True)
    error = validate_recipe_payload(data)

    if error is not None:
        return jsonify(error), 400

    try:
        new_recipe = Recipe(
            title=data["title"],
            ingredients=data["ingredients"],
            instructions=data.get("instructions", ""),
            is_public=1 if data.get("is_public", True) else 0,
            user_id=user_id,
            prep_time=data.get("prep_time")
        )

        db.session.add(new_recipe)
        db.session.commit()
        cache.delete(list_recipes.make_cache_key(path="/recipes"))

    except IntegrityError:
        return jsonify({
            "error": "a recipe with that title already exists"
        }), 409

    return jsonify(recipe_to_dict(new_recipe)), 201

@recipes_bp.patch("/recipes/<int:recipe_id>")
@token_required
def update_recipe(recipe_id):
    user_id = g.current_user_id
    role = g.current_role

    recipe = db.session.get(Recipe, recipe_id)

    if recipe is None:
        return jsonify({"error": "recipe not found"}), 404

    if not can_manage_recipe(recipe, user_id, role):
        return jsonify({"error": "forbidden"}), 403

    data = request.get_json(silent=True)
    error = validate_recipe_payload(data, partial=True)

    if error is not None:
        return jsonify(error), 400

    if "title" in data:
        recipe.title = data["title"]
    if "ingredients" in data:
        recipe.ingredients = data["ingredients"]
    if "instructions" in data:
        recipe.instructions = data["instructions"]
    if "is_public" in data:
        recipe.is_public = 1 if data["is_public"] else 0

    try:
        db.session.commit()
        cache.delete(list_recipes.make_cache_key(path="/recipes"))
    except IntegrityError:
        return jsonify({"error": " a recipe with that title already exists"}), 409

    return jsonify(recipe_to_dict(recipe))

@recipes_bp.route("/recipes/<int:recipe_id>/tags", methods=["PUT"])
@token_required
@limiter.limit("5 per minute")
def set_recipe_tags(recipe_id):
    data = request.get_json(silent=True) or {}
    tags = data.get("tags")

    if tags is None:
        return jsonify({"error": "missing 'tags' field"}), 400

    user_id = g.current_user_id
    role = g.current_role

    recipe, error = update_recipe_tags(
        recipe_id, user_id, role, tags
    )

    if error is not None:
        msg = error.get("error", "")

        if msg == "recipe not found":
            return jsonify(error), 404
        if msg == "forbidden":
            return jsonify(error), 403

        return jsonify(error), 400

    recipe_dict = recipe_to_dict(recipe)
    recipe_dict["tags"] = [tag.name for tag in recipe.tags]

    return jsonify(recipe_dict), 200

@recipes_bp.delete("/recipes/<int:recipe_id>")
@token_required
def delete_recipe(recipe_id):
    user_id = g.current_user_id
    role = g.current_role

    recipe = db.session.get(Recipe, recipe_id)

    if recipe is None:
        return jsonify({"error": "recipe not found"}), 404

    if not can_manage_recipe(recipe, user_id, role):
        return jsonify({"error": "forbidden"}), 403

    db.session.delete(recipe)
    db.session.commit()

    cache.delete(list_recipes.make_cache_key(path="/recipes"))

    return "", 204