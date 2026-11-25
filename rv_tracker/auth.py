from datetime import datetime, timedelta, timezone
from flask import Blueprint, jsonify, request, current_app, g
import jwt
from werkzeug.security import generate_password_hash
from sqlalchemy.exc import IntegrityError
from .extensions import db
from .models import User
from .decorators import token_required

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "code": "validation_error",
            "message": "Request body must be a valid JSON object."
        }), 400

    email = data.get("email")
    password = data.get("password")

    # Validate email
    if not isinstance(email, str) or not email.strip():
        return jsonify({
            "code": "validation_error",
            "message": "Email is required."
        }), 400

    email = email.strip().lower()

    if len(email) > 255:
        return jsonify({
            "code": "validation_error",
            "message": "Email must not exceed 255 characters."
        }), 400

    # Validate password
    if not isinstance(password, str) or not password.strip():
        return jsonify({
            "code": "validation_error",
            "message": "Password is required."
        }), 400

    if len(password) < 8:
        return jsonify({
            "code": "validation_error",
            "message": "Password must be at least 8 characters long."
        }), 400

    if len(password) > 255:
        return jsonify({
            "code": "validation_error",
            "message": "Password must not exceed 255 characters."
        }), 400

    # Check for an existing user
    existing_user = User.query.filter_by(email=email).first()

    if existing_user:
        return jsonify({
            "code": "email_conflict",
            "message": "An account with this email already exists."
        }), 409

    # Create the new user
    user = User(
        email=email,
        password_hash=generate_password_hash(password)
    )

    db.session.add(user)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()

        if User.query.filter_by(email=email).first():
            return jsonify({
                "code": "email_conflict",
                "message": "An account with this email already exists."
            }), 409

        raise

    # Format the UTC creation timestamp
    created_at = user.created_at.replace(
        tzinfo=timezone.utc
    ).isoformat().replace("+00:00", "Z")

    # Return only safe public fields
    return jsonify({
        "id": user.id,
        "email": user.email,
        "created_at": created_at
    }), 201

@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True)

    # Validate the request body
    if not isinstance(data, dict):
        return jsonify({
            "code": "validation_error",
            "message": "Request body must be a valid JSON object."
        }), 400

    email = data.get("email")
    password = data.get("password")

    # Validate email and password
    if not isinstance(email, str) or not email.strip():
        return jsonify({
            "code": "validation_error",
            "message": "Email is required."
        }), 400

    if not isinstance(password, str) or not password.strip():
        return jsonify({
            "code": "validation_error",
            "message": "Password is required."
        }), 400

    email = email.strip().lower()

    # Look up the user
    user = User.query.filter_by(email=email).first()

    # Verify credentials
    if user is None or not user.check_password(password):
        return jsonify({
            "code": "invalid_credentials",
            "message": "Invalid email or password."
        }), 401

    # Read JWT settings from configuration
    secret = current_app.config["JWT_SECRET_KEY"]
    lifetime = current_app.config["JWT_ACCESS_TOKEN_LIFETIME"]

    # Build the JWT payload
    payload = {
        "sub": str(user.id),
        "role": user.role,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=lifetime)
    }

    # Generate the signed access token
    token = jwt.encode(payload, secret, algorithm="HS256")

    return jsonify({
        "access_token": token
    }), 200



@auth_bp.route("/admin-test", methods=["GET"])
@token_required
def admin_test():
    # Load the authenticated user
    user = db.session.get(User, g.user_id)

    # Check that the user still exists
    if user is None:
        return jsonify({
            "code": "unauthorized",
            "message": "User account not found."
        }), 401

    # Check the user's role
    if user.role != "admin":
        return jsonify({
            "code": "forbidden",
            "message": "Admin access required."
        }), 403

    # Return a successful admin-only response
    return jsonify({
        "message": "Admin access granted."
    }), 200
