"""Authentication helpers and the access policy for the admin API."""
from functools import wraps

from flask import g, jsonify, request

from auth import decode_access_token
from models import User, db

CUSTOMER_DATA_SECTIONS = {"bookings", "contacts", "enquiries", "calls", "quotations", "payments", "subscribers"}
OPEN_TO_ALL_STAFF = {"me", "stats"}
SALES_WRITE_SECTIONS = {"bookings", "contacts", "enquiries", "calls", "quotations", "payments"}


def get_current_user_from_request():
    if "current_user" in g:
        return g.current_user
    g.current_user = None
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        try:
            user_id = decode_access_token(auth_header.split(" ", 1)[1]).get("user_id")
            if user_id:
                g.current_user = db.session.get(User, user_id)
        except Exception:
            pass
    return g.current_user


def section_allowed(role: str, section: str, method: str) -> bool:
    """Decides what each staff role may do in a section of /api/admin/<section>/..."""
    if role == "admin" or section in OPEN_TO_ALL_STAFF:
        return True
    if section == "users":
        return False
    if role == "sales":
        # Sales can read the catalogue to answer customers, but only change customer records.
        return method in ("GET", "HEAD", "OPTIONS") or section in SALES_WRITE_SECTIONS
    if role == "editor":
        return section not in CUSTOMER_DATA_SECTIONS
    return False


def enforce_admin_policy():
    """Runs before every request, so a route cannot be left unprotected by forgetting a decorator."""
    path = request.path
    if not path.startswith("/api/admin/") or request.method == "OPTIONS" or path == "/api/admin/login":
        return None
    user = get_current_user_from_request()
    if not user:
        return jsonify({"status": 0, "message": "Authentication required. Please log in."}), 401
    if not user.is_admin:
        return jsonify({"status": 0, "message": "Administrator access is required."}), 403
    section = path[len("/api/admin/"):].split("/", 1)[0]
    if not section_allowed(user.role, section, request.method):
        return jsonify({"status": 0, "message": "Your role does not have access to this section."}), 403
    return None


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = get_current_user_from_request()
        if not user:
            return jsonify({"status": 0, "message": "Authentication required. Please log in."}), 401
        if not user.is_admin:
            return jsonify({"status": 0, "message": "Administrator access is required."}), 403
        return fn(*args, **kwargs)
    return wrapper
