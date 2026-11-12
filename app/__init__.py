"""Authentic Reach Flask application factory."""
from __future__ import annotations

from flask import Flask, jsonify

from app.config import Config
from app.db import init_db
from app.extensions import cors


def create_app(config_object=Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_object)
    config_object.validate()  # fail fast on a half-configured Supabase setup

    cors.init_app(
        app,
        resources={r"/api/*": {"origins": config_object.CORS_ORIGINS}},
        supports_credentials=False,
        allow_headers=["Content-Type", "Authorization"],
        methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    )

    init_db()

    from app.auth.routes import auth_bp
    from app.dashboard.routes import dashboard_bp
    from app.social_data.routes import social_data_bp
    from app.analytics.routes import analytics_bp
    from app.reports.routes import reports_bp
    from app.profile.routes import profile_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(social_data_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(profile_bp)

    @app.get("/api/health")
    def health():
        mode = "supabase" if config_object.supabase_configured() else "sqlite"
        return jsonify({
            "status": "ok",
            "service": "authentic-reach-api",
            "auth_mode": mode,
            "database": "postgres" if mode == "supabase" else "sqlite",
        })

    @app.errorhandler(404)
    def not_found(_e):
        return jsonify({"error": "NotFound", "message": "Endpoint not found."}), 404

    @app.errorhandler(405)
    def method_not_allowed(_e):
        return jsonify({"error": "MethodNotAllowed", "message": "Method not allowed."}), 405

    @app.errorhandler(500)
    def server_error(_e):
        return jsonify({"error": "ServerError", "message": "Internal server error."}), 500

    return app
