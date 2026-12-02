import os
from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException
from config import DevelopmentConfig, TestingConfig, ProductionConfig
from .extensions import db, migrate
from .maintenance import maintenance_bp
from .models import User
from .auth import auth_bp
from .users import users_bp


def create_app(config_name=None):
    config_name = config_name or os.getenv("APP_CONFIG", "development")
    app = Flask(__name__)

    config_options = {
        "development": DevelopmentConfig,
        "testing": TestingConfig,
        "production": ProductionConfig,
    }

    config_class = config_options.get(config_name, DevelopmentConfig)
    app.config.from_object(config_class)

    db.init_app(app)
    migrate.init_app(app, db)

    app.register_blueprint(maintenance_bp)
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(users_bp, url_prefix="/auth")

        # Convert Flask HTTP errors into consistent JSON responses
    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        error_codes = {
            400: "validation_error",
            401: "unauthorized",
            403: "forbidden",
            404: "not_found",
            405: "method_not_allowed",
        }

        code = error_codes.get(error.code, "http_error")

        return jsonify({
            "code": code,
            "message": error.description
        }), error.code

    # Handle unexpected server errors without exposing details
    @app.errorhandler(500)
    def handle_internal_error(error):
        db.session.rollback()

        app.logger.error(
            "Internal server error",
            exc_info=True
        )

        return jsonify({
            "code": "internal_error",
            "message": "An internal server error occurred."
        }), 500

    return app