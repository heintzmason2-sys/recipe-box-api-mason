from recipes_service.models import Recipe, RecipeTag
from recipes_service.extensions import db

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

def validate_tags(tags):
    if not isinstance(tags, list):
        return {"error": "tags must be a list"}

    if len(tags) > 10:
        return {"error": "cannot have more than 10 tags"}

    for raw in tags:
        if not isinstance(raw, str):
            return {"error": f"Invalid tag {raw!r}: must be a string"}

        tag = raw.strip()

        if not (2 <= len(tag) <= 20):
            return {"error": f"Invalid tag '{raw}': must be between 2 and 20 characters"}

        if not any(ch.isalpha() for ch in tag):
            return {"error": f"Invalid tag '{raw}': must contain at least one letter"}
    return None

def update_recipe_tags(recipe_id, user_id, role, tags):
    recipe = list_recipe_by_id_orm(recipe_id)
    if recipe is None:
        return None, {"error": "recipe not found"}

    if not can_manage_recipe(recipe, user_id, role):
        return None, {"error": "forbidden"}

    error = validate_tags(tags)
    if error is not None:
        return None, error

    recipe.tags.clear()

    for raw in tags:
        name = raw.strip()
        recipe.tags.append(RecipeTag(name=name))
    db.session.commit()
    return recipe, None