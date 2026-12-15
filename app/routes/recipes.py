import asyncio
import httpx
from flask import Blueprint, jsonify, request, g
from sqlalchemy.exc import IntegrityError
from flask import current_app
from app.auth.decorators import token_required, optional_token
from app import db
from app.serializers import recipe_to_dict
from app.models import Recipe
from app.extensions import cache, limiter
from app.services.recipe_service import(
    can_view_recipe,
    list_recipes_for_user,
    list_public_recipes_orm,
    list_recipe_by_id_orm,
    validate_recipe_payload,
    can_manage_recipe,
    update_recipe_tags
)

recipes_bp = Blueprint("recipes", __name__)


@recipes_bp.get("/")
def hello():
    return jsonify({"message": "Recipe Box API", "recipes": "/recipes"})

@recipes_bp.route("/recipes/async-demo", methods=["GET"])
async def async_demo():
    base_url = current_app.config["SLOW_SERVICE_BASE_URL"]
    ingredients = ["egg", "milk", "flour"]
    async with httpx.AsyncClient(base_url=base_url) as client:
        coros = [client.get(f"/nutrition/{name}") for name in ingredients]
        responses = await asyncio.gather(*coros)
    data = [resp.json() for resp in responses]
    return jsonify(data)

@recipes_bp.route("/nutrition_label", methods=["GET"])
async def nutrition_label():
    base_url = current_app.config["SLOW_SERVICE_BASE_URL"]
    ingredients = ["eggs", "milk", "peanut butter"]

    async with httpx.AsyncClient(base_url=base_url) as client:
        coros = [client.get(f"/nutrition/{name}") for name in ingredients]
        try:
            responses = await asyncio.wait_for(
                asyncio.gather(*coros),
                timeout=1.5,
            )
            data = []
            for name, resp in zip(ingredients, responses):
                data.append({
                    "name": name,
                    "nutrition": resp.json()
                })
        except Exception:
            data = [
                {"name": name, "nutrition": {"status": "fallback"}}
                for name in ingredients
            ]

    return jsonify({"ingredients": data}), 200

@recipes_bp.get("/recipes")
@cache.cached(timeout=30)
def list_recipes():
    print("Hit list_recipes view function")
    rows = list_public_recipes_orm()
    return jsonify({
        "marker": "fresh-from-view",
        "recipes": [recipe_to_dict(r) for r in rows],
    })


@recipes_bp.get("/recipes/<int:recipe_id>")
@optional_token
def get_recipe(recipe_id):
    
    row = list_recipe_by_id_orm(recipe_id)
    if row is None:
        return jsonify({"error": "recipe not found"}), 404
    user = None
    if g.get("current_user_id") is not None:
        user = {"id": g.current_user_id, "role": g.current_role}
    
    if not can_view_recipe(row, user):
        return jsonify({"error": "recipe not found"}), 404
    return jsonify(recipe_to_dict(row))

@recipes_bp.get("/my-recipes")
@token_required
def my_recipes():
    user_id = g.current_user_id
    rows = list_recipes_for_user(user_id)
    return jsonify([recipe_to_dict(row) for row in rows]), 200
   


@recipes_bp.post("/recipes")
@token_required
def create_recipe():
    
    user_id = g.current_user_id

    data = request.get_json(silent=True)
    error = validate_recipe_payload(data)
    if error is not None:
        return jsonify(error), 400

    try:
        new_recipe = Recipe (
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
        return jsonify({"error": "a recipe with that title already exists"}), 409
    return jsonify(recipe_to_dict(new_recipe)), 201


@recipes_bp.patch("/recipes/<int:recipe_id>")
@token_required
def update_recipe(recipe_id):
    # ✅ use identity from the decorator
    user_id = g.current_user_id
    role = g.current_role

    recipe = db.session.get(Recipe, recipe_id)

    if recipe is None:
        return jsonify({"error": "recipe not found"}), 404
    if not can_manage_recipe(recipe, user_id, role):
        return jsonify({"error":  "forbidden"}), 403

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

    recipe, error = update_recipe_tags(recipe_id, user_id, role, tags)

    if error is not None:
        msg = error.get("error", "")
        if msg == "recipe not found":
            return jsonify(error), 404
        if msg == "forbidden":
            return jsonify(error), 403
        return jsonify(error), 400
    recipe_dict = recipe_to_dict(recipe)

    recipe_dict["tags"] = [t.name for t in recipe.tags]

    return jsonify(recipe_dict), 200


@recipes_bp.delete("/recipes/<int:recipe_id>")
@token_required
def delete_recipe(recipe_id):
    # ✅ use identity from the decorator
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