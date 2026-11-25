from functools import wraps
from flask import request, jsonify, current_app, g
import jwt


def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):

        # Read the Authorization header
        auth_header = request.headers.get("Authorization", "")

        if not auth_header.startswith("Bearer "):
            return jsonify({
                "code": "unauthorized",
                "message": "Missing or invalid access token."
            }), 401

        # Extract the token
        token = auth_header[7:].strip()

        if not token:
            return jsonify({
                "code": "unauthorized",
                "message": "Missing or invalid access token."
            }), 401

        try:
            # Decode and verify the JWT
            payload = jwt.decode(
                token,
                current_app.config["JWT_SECRET_KEY"],
                algorithms=["HS256"],
                options={"require": ["sub", "exp"]}
            )

            # Store the authenticated user's ID
            g.user_id = int(payload["sub"])

        except jwt.ExpiredSignatureError:
            return jsonify({
                "code": "unauthorized",
                "message": "Access token has expired."
            }), 401

        except (jwt.InvalidTokenError, ValueError, TypeError):
            return jsonify({
                "code": "unauthorized",
                "message": "Missing or invalid access token."
            }), 401

        # Allow the protected route to execute
        return f(*args, **kwargs)

    return decorated