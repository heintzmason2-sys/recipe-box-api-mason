from functools import wraps

import jwt
from flask import current_app, g, jsonify, request
from jwt import ExpiredSignatureError, InvalidTokenError

from app.extensions import db
from app.models import User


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

        user = db.session.get(User, g.current_user_id)
        if user is None:
            return jsonify({"error": "Invalid Token"}), 401

        g.current_role = user.role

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

        user = db.session.get(User, g.current_user_id)
        if user is None:
            return jsonify({"error": "Invalid token"}), 401

        g.current_role = user.role
        if g.current_role not in ("user", "admin"):
            return jsonify({"error": "Invalid token"}), 401

        return f(*args, **kwargs)

    return wrapper