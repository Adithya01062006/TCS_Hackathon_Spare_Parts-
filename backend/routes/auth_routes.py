"""Authentication and User Profile REST routes."""
from flask import Blueprint, g, jsonify, request
from sqlalchemy import or_

from database.db import db
from models import User
from services.auth_service import (
    create_access_token,
    revoke_token,
    token_required,
)

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")

VALID_ROLES = {"admin", "engineer", "inventory_manager"}


@auth_bp.post("/register")
def register():
    """Register a new user account with hashed password and return a JWT."""
    data = request.get_json(silent=True) or {}

    username = (data.get("username") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    full_name = (data.get("full_name") or "").strip()
    department = (data.get("department") or "Operations").strip()
    role = (data.get("role") or "engineer").strip().lower()

    if not username or len(username) < 3:
        return jsonify({"error": "Username must be at least 3 characters."}), 400
    if not email or "@" not in email:
        return jsonify({"error": "A valid email address is required."}), 400
    if not password or len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters."}), 400
    if not full_name:
        return jsonify({"error": "Full name is required."}), 400
    if role not in VALID_ROLES:
        role = "engineer"

    existing = User.query.filter(
        or_(User.username == username, User.email == email)
    ).first()
    if existing:
        return jsonify({"error": "Username or email is already registered."}), 409

    user = User(
        username=username,
        email=email,
        full_name=full_name,
        department=department,
        role=role,
        phone=(data.get("phone") or "").strip() or None,
    )
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    token = create_access_token(user)
    return jsonify({"token": token, "user": user.to_dict()}), 201


@auth_bp.post("/login")
def login():
    """Authenticate user by username or email and return a JWT."""
    data = request.get_json(silent=True) or {}
    identifier = (data.get("identifier") or data.get("email") or data.get("username") or "").strip()
    password = data.get("password") or ""

    if not identifier or not password:
        return jsonify({"error": "Username/email and password are required."}), 400

    user = User.query.filter(
        or_(User.username == identifier, User.email == identifier.lower())
    ).first()

    if not user or not user.check_password(password):
        return jsonify({"error": "Invalid credentials."}), 401
    if not user.is_active:
        return jsonify({"error": "Account is deactivated."}), 403

    token = create_access_token(user)
    return jsonify({"token": token, "user": user.to_dict()}), 200


@auth_bp.post("/logout")
@token_required
def logout():
    """Revoke the current session token."""
    revoke_token(g.current_token)
    return jsonify({"message": "Logged out successfully."}), 200


@auth_bp.get("/me")
@token_required
def get_profile():
    """Return authenticated user profile and preferences."""
    return jsonify({"user": g.current_user.to_dict()}), 200


@auth_bp.put("/me")
@token_required
def update_profile():
    """Update authenticated user's profile and notification settings."""
    user = g.current_user
    data = request.get_json(silent=True) or {}

    if "full_name" in data:
        full_name = (data.get("full_name") or "").strip()
        if not full_name:
            return jsonify({"error": "Full name cannot be empty."}), 400
        user.full_name = full_name

    if "email" in data:
        email = (data.get("email") or "").strip().lower()
        if not email or "@" not in email:
            return jsonify({"error": "Valid email is required."}), 400
        conflict = User.query.filter(User.email == email, User.id != user.id).first()
        if conflict:
            return jsonify({"error": "Email already in use."}), 409
        user.email = email

    if "department" in data:
        user.department = (data.get("department") or "Operations").strip()
    if "phone" in data:
        user.phone = (data.get("phone") or "").strip() or None
    if "low_stock_alert_enabled" in data:
        user.low_stock_alert_enabled = bool(data["low_stock_alert_enabled"])
    if "maintenance_alert_days" in data:
        try:
            days = int(data["maintenance_alert_days"])
        except (TypeError, ValueError):
            return jsonify({"error": "maintenance_alert_days must be an integer."}), 400
        if days < 1 or days > 90:
            return jsonify({"error": "maintenance_alert_days must be between 1 and 90."}), 400
        user.maintenance_alert_days = days

    db.session.commit()
    return jsonify({"user": user.to_dict(), "message": "Profile updated."}), 200


@auth_bp.post("/change-password")
@token_required
def change_password():
    """Verify current password and update to a new hashed password."""
    user = g.current_user
    data = request.get_json(silent=True) or {}
    current_password = data.get("current_password") or ""
    new_password = data.get("new_password") or ""

    if not user.check_password(current_password):
        return jsonify({"error": "Current password is incorrect."}), 400
    if len(new_password) < 6:
        return jsonify({"error": "New password must be at least 6 characters."}), 400

    user.set_password(new_password)
    db.session.commit()
    return jsonify({"message": "Password changed successfully."}), 200
