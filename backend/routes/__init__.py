"""Blueprint registration package."""
from .ai_routes import ai_bp
from .auth_routes import auth_bp
from .dashboard_routes import dashboard_bp
from .inventory_routes import inventory_bp
from .machine_routes import machine_bp
from .maintenance_routes import maintenance_bp
from .purchase_request_routes import purchase_request_bp
from .report_routes import report_bp
from .user_routes import user_bp

__all__ = [
    "auth_bp",
    "dashboard_bp",
    "inventory_bp",
    "machine_bp",
    "maintenance_bp",
    "ai_bp",
    "report_bp",
    "user_bp",
    "purchase_request_bp",
]
