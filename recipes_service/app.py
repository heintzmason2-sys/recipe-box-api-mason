import os
from flask import Flask
from dotenv import load_dotenv

from app.config import DevelopmentConfig
from recipes_service.extensions import db, migrate, cache, limiter
from recipes_service.routes import recipes_bp


def create_app(config_class=DevelopmentConfig):
    load_dotenv()

    app = Flask(__name__)
    app.config.from_object(config_class)

    app.config["JWT_SECRET"] = os.getenv("JWT_SECRET")
    app.config["INTERNAL_SERVICE_TOKEN"] = os.getenv(
        "INTERNAL_SERVICE_TOKEN"
    )

    if not app.config["JWT_SECRET"]:
        raise RuntimeError("JWT_SECRET is not configured")

    if not app.config["INTERNAL_SERVICE_TOKEN"]:
        raise RuntimeError("INTERNAL_SERVICE_TOKEN is not configured")

    db_path = os.path.join(app.instance_path, app.config["DATABASE"])
    app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{db_path}"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    db.init_app(app)
    migrate.init_app(
        app,
        db,
        directory=os.path.join(os.path.dirname(__file__), "migrations")
    )
    cache.init_app(app)
    limiter.init_app(app)

    app.register_blueprint(recipes_bp)

    return app