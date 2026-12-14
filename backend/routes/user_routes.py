"""Admin-only User & Role Management REST routes."""
from flask import Blueprint, g, jsonify, request
from sqlalchemy import or_

from database.db import db
from models import User
from services.auth_service import roles_required

user_bp = Blueprint("users", __name__, url_prefix="/api/users")

VALID_ROLES = {"admin", "engineer", "inventory_manager"}


@user_bp.get("")
@roles_required("admin")
def list_users():
    """List all users for Admin management."""
    users = User.query.order_by(User.created_at.desc()).all()
    return jsonify({"users": [u.to_dict() for u in users]}), 200


@user_bp.post("")
@roles_required("admin")
def create_user():
    """Create a new user with any of the 3 valid roles (Admin only)."""
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    email = (data.get("email") or "").strip().lower()
    full_name = (data.get("full_name") or "").strip()
    password = data.get("password") or ""
    role = (data.get("role") or "engineer").strip().lower()
    department = (data.get("department") or "Operations").strip()

    if len(username) < 3 or "@" not in email or not full_name or len(password) < 6:
        return (
            jsonify(
                {
                    "error": "Valid username (3+ chars), email, full_name, and password (6+ chars) are required."
                }
            ),
            400,
        )
    if role not in VALID_ROLES:
        return jsonify({"error": "Role must be admin, engineer, or inventory_manager."}), 400

    if User.query.filter(or_(User.username == username, User.email == email)).first():
        return jsonify({"error": "Username or email already exists."}), 409

    user = User(
        username=username,
        email=email,
        full_name=full_name,
        role=role,
        department=department,
    )
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return jsonify({"user": user.to_dict(), "message": "User created."}), 201


@user_bp.patch("/<int:user_id>")
@roles_required("admin")
def update_user_role_or_status(user_id: int):
    """Update a user's role, department, or active status (Admin only)."""
    user = User.query.get_or_404(user_id)
    data = request.get_json(silent=True) or {}

    if "role" in data:
        new_role = (data["role"] or "").strip().lower()
        if new_role not in VALID_ROLES:
            return jsonify({"error": "Role must be admin, engineer, or inventory_manager."}), 400
        if user.id == g.current_user.id and new_role != "admin":
            return jsonify({"error": "You cannot demote your own active admin account."}), 400
        user.role = new_role

    if "department" in data:
        user.department = (data["department"] or "Operations").strip()

    if "is_active" in data:
        active = bool(data["is_active"])
        if user.id == g.current_user.id and not active:
            return jsonify({"error": "You cannot deactivate your own active admin account."}), 400
        user.is_active = active

    db.session.commit()
    return jsonify({"user": user.to_dict(), "message": "User updated."}), 200
