# backend/__init__.py
# Flask application factory — keeps app creation clean and testable

from flask import Flask
from flask_cors import CORS
from .models.database import db
from .routes.documents import documents_bp
from .routes.queries import queries_bp
from .routes.health import health_bp
import os


def create_app(config_overrides: dict = None) -> Flask:
    """
    Application factory. Creates and configures the Flask app.
    Using a factory pattern allows multiple instances (e.g., for testing).
    """
    app = Flask(__name__)

    # ── Core Config ──────────────────────────────────────────────────────────
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-secret-change-in-production")
    app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
        "DATABASE_URL", "sqlite:///rag_app.db"
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB upload limit

    # Apply any test/runtime overrides
    if config_overrides:
        app.config.update(config_overrides)

    # ── Extensions ───────────────────────────────────────────────────────────
    CORS(app, resources={r"/api/*": {"origins": os.getenv("ALLOWED_ORIGINS", "*")}})
    db.init_app(app)

    # ── Blueprints ───────────────────────────────────────────────────────────
    app.register_blueprint(health_bp, url_prefix="/api")
    app.register_blueprint(documents_bp, url_prefix="/api/documents")
    app.register_blueprint(queries_bp, url_prefix="/api/queries")

    # ── DB Init ──────────────────────────────────────────────────────────────
    with app.app_context():
        db.create_all()

    return app
