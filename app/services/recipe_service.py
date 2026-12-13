from app.models import Recipe
from app.extensions import db
def can_view_recipe(recipe, user):
    if recipe.is_public:
        return True
    if user is None:
        return False
    if recipe.user_id == user["id"]:
        return True
    if user["role"] == "admin":
        return True
    return False

def can_manage_recipe(recipe, user_id, role):
    return recipe.user_id == user_id or role == "admin"

def validate_recipe_payload(data, partial=False):
    if not isinstance(data, dict):
        return {"error": "JSON body must be an object"}

    allowed_fields = {"title", "ingredients", "instructions", "is_public"}

    if not set(data).issubset(allowed_fields):
        return {"error": "unexpected fields in request"}

    if not partial or "title" in data:
        if not isinstance(data.get("title"), str) or not data["title"].strip():
            return {"error": "title must be a non-empty string"}

    if not partial or "ingredients" in data:
        if not isinstance(data.get("ingredients"), str) or not data["ingredients"].strip():
            return {"error": "ingredients must be a non-empty string"}

    if "instructions" in data and not isinstance(data["instructions"], str):
        return {"error": "instructions must be a string"}

    if "is_public" in data and not isinstance(data["is_public"], bool):
        return {"error": "is_public must be a boolean"}

    if partial and not data:
        return {"error": "nothing to update"}

    return None

def list_recipes_for_user(user_id: int):
    return (
        Recipe.query
        .filter_by(user_id=user_id)
        .order_by(Recipe.id)
        .all()
    )

def list_public_recipes_orm():
    return (
        Recipe.query
        .filter(Recipe.is_public == True)
        .order_by(Recipe.id.asc())
        .all()
    )

def list_recipe_by_id_orm(recipe_id: int):
    return db.session.get(Recipe, recipe_id)