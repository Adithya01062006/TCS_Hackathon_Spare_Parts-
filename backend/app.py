"""Flask REST API entry point for Spare Parts AI Planner."""
import os
import sys

# Ensure backend root is on sys.path when launched from parent directory or gunicorn
BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from config.settings import Config
from database.db import db
from routes import (
    ai_bp,
    auth_bp,
    dashboard_bp,
    inventory_bp,
    machine_bp,
    maintenance_bp,
    purchase_request_bp,
    report_bp,
    user_bp,
)

FRONTEND_DIST_DIR = os.path.abspath(
    os.path.join(BACKEND_DIR, "..", "frontend", "dist")
)


def create_app(config_object=Config) -> Flask:
    """Application factory creating and configuring the Flask app."""
    app = Flask(__name__, static_folder=None)
    app.config.from_object(config_object)

    db.init_app(app)
    CORS(
        app,
        resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}},
        supports_credentials=True,
    )

    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(inventory_bp)
    app.register_blueprint(machine_bp)
    app.register_blueprint(maintenance_bp)
    app.register_blueprint(ai_bp)
    app.register_blueprint(report_bp)
    app.register_blueprint(user_bp)
    app.register_blueprint(purchase_request_bp)

    @app.get("/api/health")
    def health_check():
        """Health-check endpoint verifying API and MySQL database connectivity."""
        db_status = "disconnected"
        db_error = None
        try:
            db.session.execute(text("SELECT 1"))
            db_status = "connected"
        except Exception as exc:  # noqa: BLE001
            db_error = str(exc)

        status_code = 200 if db_status == "connected" else 503
        payload = {
            "status": "healthy" if db_status == "connected" else "degraded",
            "database": db_status,
            "environment": app.config.get("FLASK_ENV", "production"),
        }
        if db_error:
            payload["detail"] = db_error
        return jsonify(payload), status_code

    @app.get("/")
    @app.get("/<path:path>")
    def serve_frontend(path: str = ""):
        """Serve built React SPA when frontend/dist exists; otherwise API info JSON."""
        if path.startswith("api/"):
            return jsonify({"error": "API endpoint not found."}), 404

        if os.path.isdir(FRONTEND_DIST_DIR):
            candidate = os.path.join(FRONTEND_DIST_DIR, path)
            if path and os.path.isfile(candidate):
                return send_from_directory(FRONTEND_DIST_DIR, path)
            index_file = os.path.join(FRONTEND_DIST_DIR, "index.html")
            if os.path.isfile(index_file):
                return send_from_directory(FRONTEND_DIST_DIR, "index.html")

        return jsonify(
            {
                "service": "Spare Parts AI Planner API",
                "status": "running",
                "health": "/api/health",
            }
        ), 200

    @app.errorhandler(OperationalError)
    def handle_db_operational_error(_err):
        db.session.rollback()
        return (
            jsonify(
                {
                    "error": "Database connection failed. Verify MySQL is running, backend/.env has valid credentials, and the spare_parts_ai_planner schema is initialized."
                }
            ),
            503,
        )

    @app.errorhandler(404)
    def not_found(_err):
        return jsonify({"error": "Resource not found."}), 404

    @app.errorhandler(500)
    def internal_error(_err):
        db.session.rollback()
        return jsonify({"error": "Internal server error."}), 500

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=app.config["FLASK_ENV"] == "development")
