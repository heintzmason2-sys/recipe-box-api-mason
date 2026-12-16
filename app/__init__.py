"""Recipe Box API.

Flask application factory with authentication, authorization,
recipe management, SQLAlchemy persistence, caching, and rate limiting.
"""

from flask import Flask
from app.config import DevelopmentConfig
import os
from dotenv import load_dotenv
from app.routes.auth import auth_bp
from app.extensions import db, migrate, cache, limiter
from app.routes.gateway_routes import gateway_auth_bp

load_dotenv()
def create_app(config_class=DevelopmentConfig):
    app = Flask(__name__)
    app.register_blueprint(gateway_auth_bp)
    app.config.from_object(config_class)
    app.config["JWT_SECRET"] = os.getenv("JWT_SECRET")
    if not app.config["JWT_SECRET"]:
        raise RuntimeError("JWT_SECRET is not configured")
    db_path = os.path.join(app.instance_path, app.config["DATABASE"])
    app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{db_path}"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    db.init_app(app)
    migrate.init_app(app, db)
    cache.init_app(app)
    limiter.init_app(app)
    from app.routes.recipes import recipes_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(recipes_bp)
    return app

