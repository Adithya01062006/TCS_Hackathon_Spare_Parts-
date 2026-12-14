"""JWT authentication helpers and route protection decorators."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from functools import wraps
from typing import Callable

import jwt
from flask import current_app, g, jsonify, request

from models import User

# In-memory revoked token jti/raw token cache for active server process
REVOKED_TOKENS: set[str] = set()


def create_access_token(user: User) -> str:
    """Create a signed JWT token for an authenticated user."""
    exp_hours = current_app.config.get("JWT_EXPIRATION_HOURS", 24)
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user.id),
        "username": user.username,
        "role": user.role,
        "iat": now,
        "exp": now + timedelta(hours=exp_hours),
    }
    return jwt.encode(
        payload,
        current_app.config["JWT_SECRET_KEY"],
        algorithm="HS256",
    )


def revoke_token(token: str) -> None:
    """Mark a JWT token as revoked upon user logout."""
    if token:
        REVOKED_TOKENS.add(token)


def extract_bearer_token() -> str | None:
    """Extract bearer token from Authorization header."""
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return auth_header.split(" ", 1)[1].strip()
    return None


def token_required(fn: Callable) -> Callable:
    """Decorator enforcing valid, non-revoked JWT authentication."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        token = extract_bearer_token()
        if not token:
            return jsonify({"error": "Authentication token is required."}), 401
        if token in REVOKED_TOKENS:
            return jsonify({"error": "Session has been logged out. Please login again."}), 401

        try:
            payload = jwt.decode(
                token,
                current_app.config["JWT_SECRET_KEY"],
                algorithms=["HS256"],
            )
            user_id = int(payload["sub"])
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Authentication token has expired."}), 401
        except (jwt.InvalidTokenError, KeyError, ValueError):
            return jsonify({"error": "Invalid authentication token."}), 401

        user = User.query.get(user_id)
        if not user or not user.is_active:
            return jsonify({"error": "User account not found or inactive."}), 401

        g.current_user = user
        g.current_token = token
        return fn(*args, **kwargs)

    return wrapper


def roles_required(*allowed_roles: str) -> Callable:
    """Decorator enforcing both JWT authentication and allowed user role(s)."""

    def decorator(fn: Callable) -> Callable:
        @wraps(fn)
        @token_required
        def wrapper(*args, **kwargs):
            if g.current_user.role not in allowed_roles:
                return (
                    jsonify(
                        {
                            "error": f"Access denied. Allowed roles: {', '.join(allowed_roles)}."
                        }
                    ),
                    403,
                )
            return fn(*args, **kwargs)

        return wrapper

    return decorator
