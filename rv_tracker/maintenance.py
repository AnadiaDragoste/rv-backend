
from datetime import date
from decimal import Decimal, InvalidOperation

from flask import Blueprint, jsonify, request, g

from .decorators import token_required
from .models import MaintenanceRecord
from .extensions import db


maintenance_bp = Blueprint("maintenance", __name__)


# Health check endpoint
@maintenance_bp.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "healthy"}), 200


# List maintenance records


@maintenance_bp.route("/maintenance_records", methods=["GET"])
@token_required
def get_maintenance_records():
    # Read pagination parameters
    page_value = request.args.get("page", "1")
    per_page_value = request.args.get("per_page", "10")

    # Validate integer values
    try:
        page = int(page_value)
        per_page = int(per_page_value)
    except (ValueError, TypeError):
        return jsonify({
            "code": "validation_error",
            "message": "page and per_page must be integers."
        }), 400

    # Validate allowed ranges
    if page < 1:
        return jsonify({
            "code": "validation_error",
            "message": "page must be at least 1."
        }), 400

    if per_page < 1 or per_page > 50:
        return jsonify({
            "code": "validation_error",
            "message": "per_page must be between 1 and 50."
        }), 400

    # Query only the logged-in user's records
    query = MaintenanceRecord.query.filter_by(
        user_id=g.user_id
    )

    # Count all matching records
    total = query.count()

    # Calculate total pages
    pages = (total + per_page - 1) // per_page

    # Calculate where this page starts
    offset = (page - 1) * per_page

    # Fetch only the requested page
    records = query.order_by(
        MaintenanceRecord.id
    ).offset(offset).limit(per_page).all()

    # Convert records to JSON-friendly dictionaries
    results = []

    for record in records:
        results.append({
            "id": record.id,
            "user_id": record.user_id,
            "title": record.title,
            "category": record.category,
            "description": record.description,
            "service_date": (
                record.service_date.isoformat()
                if record.service_date else None
            ),
            "cost": (
                str(record.cost)
                if record.cost is not None else None
            ),
            "created_at": record.created_at.isoformat()
        })

    # Return items and pagination metadata
    return jsonify({
        "items": results,
        "page": page,
        "per_page": per_page,
        "total": total,
        "pages": pages
    }), 200


# Create a maintenance record
@maintenance_bp.route("/maintenance_records", methods=["POST"])
@token_required
def create_maintenance_record():
    # Read the JSON request body
    data = request.get_json(silent=True)

    # Validate JSON
    if not isinstance(data, dict):
        return jsonify({
            "code": "validation_error",
            "message": "Request body must be a valid JSON object."
        }), 400

    # Get required fields
    title = data.get("title")
    category = data.get("category")

    # Validate title
    if not isinstance(title, str) or not title.strip():
        return jsonify({
            "code": "validation_error",
            "message": "Title is required."
        }), 400

    # Validate category
    if not isinstance(category, str) or not category.strip():
        return jsonify({
            "code": "validation_error",
            "message": "Category is required."
        }), 400

    # Clean up required values
    title = title.strip()
    category = category.strip()

    # Check database length limits
    if len(title) > 255 or len(category) > 100:
        return jsonify({
            "code": "validation_error",
            "message": "Title or category exceeds the allowed length."
        }), 400

    # Validate optional description
    description = data.get("description")

    if description is not None and not isinstance(description, str):
        return jsonify({
            "code": "validation_error",
            "message": "Description must be text."
        }), 400

    # Validate optional service date
    service_date = data.get("service_date")

    if service_date is not None:
        try:
            service_date = date.fromisoformat(service_date)
        except (ValueError, TypeError):
            return jsonify({
                "code": "validation_error",
                "message": "Service date must be YYYY-MM-DD."
            }), 400

    # Validate optional cost
    cost = data.get("cost")

    if cost is not None:
        try:
            if isinstance(cost, bool):
                raise ValueError

            cost = Decimal(str(cost))

            if not cost.is_finite() or cost < 0 or cost > Decimal("99999999.99"):
                raise ValueError

            if cost.as_tuple().exponent < -2:
                raise ValueError

        except (InvalidOperation, ValueError, TypeError):
            return jsonify({
                "code": "validation_error",
                "message": "Cost must be a non-negative amount with at most two decimal places."
            }), 400

    # Create a record owned by the authenticated user
    new_record = MaintenanceRecord(
        user_id=g.user_id,
        title=title,
        category=category,
        description=description,
        service_date=service_date,
        cost=cost
    )

    # Save to the database
    db.session.add(new_record)
    db.session.commit()

    # Return the newly created record
    return jsonify({
        "id": new_record.id,
        "user_id": new_record.user_id,
        "title": new_record.title,
        "category": new_record.category,
        "description": new_record.description,
        "service_date": (
            new_record.service_date.isoformat()
            if new_record.service_date else None
        ),
        "cost": (
            str(new_record.cost)
            if new_record.cost is not None else None
        ),
        "created_at": new_record.created_at.isoformat()
    }), 201



# Get one maintenance record by ID
@maintenance_bp.route("/maintenance_records/<int:record_id>", methods=["GET"])
@token_required
def get_maintenance_record(record_id):
    # Look up the record by its ID
    record = MaintenanceRecord.query.filter_by(
        id=record_id,
        user_id=g.user_id
    ).first()

    # Return JSON 404 if the record doesn't exist
    if record is None:
        return jsonify({
            "code": "not_found",
            "message": "Maintenance record not found."
        }), 404

    # Return the record as JSON
    return jsonify({
        "id": record.id,
        "user_id": record.user_id,
        "title": record.title,
        "category": record.category,
        "description": record.description,
        "service_date": (
            record.service_date.isoformat()
            if record.service_date else None
        ),
        "cost": (
            str(record.cost)
            if record.cost is not None else None
        ),
        "created_at": record.created_at.isoformat()
    }), 200



# Update an existing maintenance record
@maintenance_bp.route("/maintenance_records/<int:record_id>", methods=["PATCH"])
@token_required
def update_maintenance_record(record_id):
    # Find the record by its ID
    record = MaintenanceRecord.query.filter_by(
        id=record_id,
        user_id=g.user_id
    ).first()

    # Return JSON 404 if the record doesn't exist
    if record is None:
        return jsonify({
            "code": "not_found",
            "message": "Maintenance record not found."
        }), 404

    # Read the JSON request body
    data = request.get_json(silent=True)

    if not isinstance(data, dict) or not data:
        return jsonify({
            "code": "validation_error",
            "message": "Request body must be a non-empty JSON object."
        }), 400

    # Only these fields can be updated
    allowed_fields = {
        "title", "category", "description",
        "service_date", "cost"
    }

    # Reject unknown fields, including user_id
    if not set(data).issubset(allowed_fields):
        return jsonify({
            "code": "validation_error",
            "message": "Request contains fields that cannot be updated."
        }), 400

    # Validate and update title if provided
    if "title" in data:
        title = data["title"]

        if (
            not isinstance(title, str)
            or not title.strip()
            or len(title.strip()) > 255
        ):
            return jsonify({
                "code": "validation_error",
                "message": "Title must be non-empty text with at most 255 characters."
            }), 400

        record.title = title.strip()

    # Validate and update category if provided
    if "category" in data:
        category = data["category"]

        if (
            not isinstance(category, str)
            or not category.strip()
            or len(category.strip()) > 100
        ):
            return jsonify({
                "code": "validation_error",
                "message": "Category must be non-empty text with at most 100 characters."
            }), 400

        record.category = category.strip()

    # Validate and update description if provided
    if "description" in data:
        description = data["description"]

        if description is not None and not isinstance(description, str):
            return jsonify({
                "code": "validation_error",
                "message": "Description must be text or null."
            }), 400

        record.description = description

    # Validate and update service date if provided
    if "service_date" in data:
        service_date = data["service_date"]

        if service_date is not None:
            try:
                service_date = date.fromisoformat(service_date)
            except (ValueError, TypeError):
                return jsonify({
                    "code": "validation_error",
                    "message": "Service date must be YYYY-MM-DD or null."
                }), 400

        record.service_date = service_date

    # Validate and update cost if provided
    if "cost" in data:
        cost = data["cost"]

        if cost is not None:
            try:
                if isinstance(cost, bool):
                    raise ValueError

                cost = Decimal(str(cost))

                if (
                    not cost.is_finite()
                    or cost < 0
                    or cost > Decimal("99999999.99")
                    or cost.as_tuple().exponent < -2
                ):
                    raise ValueError

            except (InvalidOperation, ValueError, TypeError):
                return jsonify({
                    "code": "validation_error",
                    "message": "Cost must be a non-negative amount with at most two decimal places."
                }), 400

        record.cost = cost

    # Save the changes to the database
    db.session.commit()

    # Return the updated record
    return jsonify({
        "id": record.id,
        "user_id": record.user_id,
        "title": record.title,
        "category": record.category,
        "description": record.description,
        "service_date": (
            record.service_date.isoformat()
            if record.service_date else None
        ),
        "cost": (
            str(record.cost)
            if record.cost is not None else None
        ),
        "created_at": record.created_at.isoformat()
    }), 200



# Delete a maintenance record by ID
@maintenance_bp.route("/maintenance_records/<int:record_id>", methods=["DELETE"])
@token_required
def delete_maintenance_record(record_id):
    # Find the record
    record = MaintenanceRecord.query.filter_by(
        id=record_id,
        user_id=g.user_id
    ).first()

    # Return JSON 404 if the record doesn't exist
    if record is None:
        return jsonify({
            "code": "not_found",
            "message": "Maintenance record not found."
        }), 404

    # Delete the record
    db.session.delete(record)

    # Save the deletion
    db.session.commit()

    # Return success without a response body
    return "", 204
