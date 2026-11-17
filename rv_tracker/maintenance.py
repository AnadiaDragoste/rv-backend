from flask import Blueprint, jsonify
from .decorators import token_required

maintenance_bp = Blueprint("maintenance", __name__)


@maintenance_bp.route("/maintenance_records", methods=["GET"])
@token_required
def get_maintenance_records():
    return jsonify([]), 200


@maintenance_bp.route("/health", methods=["GET"])
def health_check():
    return jsonify({"status": "healthy"}), 200