from flask import Flask
from app.config import BaseConfig
from app.extensions import db, migrate
import os
from app.routes.auth import auth_bp
class UsersConfig(BaseConfig):
    DATABASE = "users.db"

def create_app(config_class=UsersConfig):
    app = Flask(__name__)
    app.config.from_object(config_class)
    app.config["JWT_SECRET"] = os.getenv("JWT_SECRET")
    if not app.config["JWT_SECRET"]:
        raise RuntimeError("JWT_SECRET is not configured")
    db_path = os.path.join(app.instance_path, app.config["DATABASE"])
    app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{db_path}"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    db.init_app(app)
    migrate.init_app(app, db)
    app.register_blueprint(auth_bp)
    return app
    