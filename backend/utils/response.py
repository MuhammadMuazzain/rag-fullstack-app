# backend/utils/response.py
# Standardized JSON response helpers — all endpoints use these for consistency.

from flask import jsonify


def success(data=None, message: str = "Success", status_code: int = 200):
    """Return a successful API response."""
    payload = {"success": True, "message": message}
    if data is not None:
        payload["data"] = data
    return jsonify(payload), status_code


def created(data=None, message: str = "Created"):
    return success(data=data, message=message, status_code=201)


def error(message: str = "An error occurred", status_code: int = 400, details=None):
    """Return an error API response."""
    payload = {"success": False, "error": message}
    if details:
        payload["details"] = details
    return jsonify(payload), status_code


def not_found(message: str = "Resource not found"):
    return error(message=message, status_code=404)


def server_error(message: str = "Internal server error"):
    return error(message=message, status_code=500)
