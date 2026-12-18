"""Recipe Box API Gateway application factory."""

from flask import Flask
from dotenv import load_dotenv

from app.routes.gateway_routes import gateway_auth_bp

load_dotenv()


def create_gateway_app():
    app = Flask(__name__)
    app.register_blueprint(gateway_auth_bp)
    return app