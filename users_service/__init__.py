import os
from flask import Flask
from app.config import BaseConfig
from users_service.extensions import db, migrate
from users_service.routes import auth_bp
from dotenv import load_dotenv

class UsersConfig(BaseConfig):
    DATABASE = "users.db"

def create_app(config_class=UsersConfig):
    load_dotenv()
    app = Flask(__name__)
    app.config.from_object(config_class)
    app.config["JWT_SECRET"] = os.getenv("JWT_SECRET")
    if not app.config["JWT_SECRET"]:
        raise RuntimeError("JWT_SECRET is not configured")
    db_path = os.path.join(app.instance_path, app.config["DATABASE"])
    app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{db_path}"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    db.init_app(app)
    migrate.init_app(
        app,
        db,
        directory=os.path.join(os.path.dirname(__file__), "migrations")
    )
    app.register_blueprint(auth_bp)
    return app
    