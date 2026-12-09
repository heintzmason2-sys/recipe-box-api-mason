from werkzeug.security import generate_password_hash, check_password_hash
from app.models import insert_user, get_user_by_username


def register_user(username: str, email: str, password: str):
    """Register a new user and return their public data"""
    if not username or not email or not password:
        raise ValueError("All fields are requiried")
    password_hash = generate_password_hash(password)
    user = insert_user(username, email, password_hash)
    return {
        "id": user["id"],
        "username": user["username"],
        "email": user["email"]
    }

def authenticate_user(username: str, password: str):
    """Checks a user's credentials."""
    if not username or not password:
        raise ValueError("username and password are required")
    user = get_user_by_username(username)
    if user is None or not check_password_hash(user["password_hash"], password):
        raise LookupError("Invalid username or password")

    return {
        "id": user["id"],
        "username": user["username"],
        "role": user["role"],
    }