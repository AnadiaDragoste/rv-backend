from flask import Blueprint, jsonify, request, g
from sqlalchemy.exc import IntegrityError

from .decorators import token_required
from .models import User
from .extensions import db
from datetime import timezone

users_bp = Blueprint("users", __name__)


@users_bp.route("/me", methods=["GET"])
@token_required
def me():
    # Load the authenticated user
    user = db.session.get(User, g.user_id)

    # Check that the user still exists
    if user is None:
        return jsonify({
            "code": "unauthorized",
            "message": "User account not found."
        }), 401

    # Format the UTC creation timestamp
    created_at = user.created_at.replace(
        tzinfo=timezone.utc
    ).isoformat().replace("+00:00", "Z")

    # Return only public user information
    return jsonify({
        "id": user.id,
        "email": user.email,
        "created_at": created_at
    }), 200


@users_bp.route("/me", methods=["PATCH"])
@token_required
def update_me():
    # Load the authenticated user
    user = db.session.get(User, g.user_id)

    # Check that the user still exists
    if user is None:
        return jsonify({
            "code": "unauthorized",
            "message": "User account not found."
        }), 401

    # Read and validate the request body
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "code": "validation_error",
            "message": "Request body must be a valid JSON object."
        }), 400

    # Define which fields can be updated
    allowed_fields = {"email"}

    # Identify fields that are not allowed
    unknown_fields = set(data.keys()) - allowed_fields

    if unknown_fields:
        return jsonify({
            "code": "validation_error",
            "message": "Request contains fields that cannot be updated."
        }), 400

    # Get the new email address
    email = data.get("email")

    # Validate the email
    if not isinstance(email, str) or not email.strip():
        return jsonify({
            "code": "validation_error",
            "message": "Email is required."
        }), 400

    # Normalize the email
    email = email.strip().lower()

    # Validate email length
    if len(email) > 255:
        return jsonify({
            "code": "validation_error",
            "message": "Email must not exceed 255 characters."
        }), 400

    # Check whether another user already has this email
    existing_user = User.query.filter_by(email=email).first()

    if existing_user is not None and existing_user.id != user.id:
        return jsonify({
            "code": "email_conflict",
            "message": "An account with this email already exists."
        }), 409

    # Update the authenticated user's email
    user.email = email

    # Save the changes to the database
    try:
        db.session.commit()

    except IntegrityError:
        db.session.rollback()

        existing_user = User.query.filter_by(email=email).first()

        if existing_user is not None and existing_user.id != user.id:
            return jsonify({
                "code": "email_conflict",
                "message": "An account with this email already exists."
            }), 409

        raise

    # Format the UTC creation timestamp
    created_at = user.created_at.replace(
        tzinfo=timezone.utc
    ).isoformat().replace("+00:00", "Z")

    # Return only safe profile fields
    return jsonify({
        "id": user.id,
        "email": user.email,
        "created_at": created_at
    }), 200