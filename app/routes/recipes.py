from flask import Blueprint, jsonify, request, g
from sqlalchemy.exc import IntegrityError
from app import token_required, optional_token, db, recipe_to_dict
from app.models import Recipe
from app.extensions import cache
recipes_bp = Blueprint("recipes", __name__)


@recipes_bp.get("/")
def hello():
    return jsonify({"message": "Recipe Box API", "recipes": "/recipes"})


@recipes_bp.get("/recipes")
@cache.cached(timeout=30)
def list_recipes():
    print("Hit list_recipes view function")
    from app.services.recipe_service import list_public_recipes_orm
    from app import recipe_to_dict
    rows = list_public_recipes_orm()
    return jsonify({
        "marker": "fresh-from-view",
        "recipes": [recipe_to_dict(r) for r in rows],
    })


@recipes_bp.get("/recipes/<int:recipe_id>")
@optional_token
def get_recipe(recipe_id):
    from app.services.recipe_service import can_view_recipe
    from app.services.recipe_service import list_recipe_by_id_orm
    from app import recipe_to_dict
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
    from app.services.recipe_service import list_recipes_for_user
    from app import recipe_to_dict
    user_id = g.current_user_id
    rows = list_recipes_for_user(user_id)
    return jsonify([recipe_to_dict(row) for row in rows]), 200
   


@recipes_bp.post("/recipes")
@token_required
def create_recipe():
    from app.services.recipe_service import validate_recipe_payload
    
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
        cache.delete_memoized(list_recipes)
    except IntegrityError:
        return jsonify({"error": "a recipe with that title already exists"}), 409
    return jsonify(recipe_to_dict(new_recipe)), 201


@recipes_bp.patch("/recipes/<int:recipe_id>")
@token_required
def update_recipe(recipe_id):
    from app import recipe_to_dict
    # ✅ use identity from the decorator
    user_id = g.current_user_id
    role = g.current_role

    recipe = Recipe.query.get(recipe_id)

    if recipe is None:
        return jsonify({"error": "recipe not found"}), 404
    if recipe.user.id != user_id and role != "admin":
        return jsonify({"error": "forbidden"}), 403

    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "a JSON body is required"}), 400
    if not isinstance(data, dict):
        return jsonify({"error": "a JSON object is required"}), 400
    
    has_updates = False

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
            has_updates = True
           

    if "is_public" in data:
        if not isinstance(data["is_public"], bool):
            return jsonify({"error": "is_public must be a boolean"}), 400
        has_updates = True
    if not has_updates:
        return jsonify({"error": "nothing to update"}), 400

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
       cache.delete_memoized(list_recipes)
    except IntegrityError:
        return jsonify({"error": " a recipe with that title already exists"}), 409
    return jsonify(recipe_to_dict(recipe))


@recipes_bp.delete("/recipes/<int:recipe_id>")
@token_required
def delete_recipe(recipe_id):
    # ✅ use identity from the decorator
    user_id = g.current_user_id
    role = g.current_role

    recipe = Recipe.query.get(recipe_id)

    if recipe is None:
        return jsonify({"error": "recipe not found"}), 404

    if recipe.user_id != user_id and role != "admin":
        return jsonify({"error": "forbidden"}), 403

    db.session.delete(recipe)
    db.session.commit()
    return "", 204