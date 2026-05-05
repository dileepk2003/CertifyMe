import logging
from flask import Blueprint, request, jsonify, current_app
from flask_login import login_user, logout_user, login_required, current_user

from backend.extensions import db
from backend.models import User, PasswordResetToken
from backend.utils import validate_signup, is_valid_email, log_reset_link

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")
logger = logging.getLogger(__name__)


@auth_bp.route("/signup", methods=["POST"])
def signup():
    data = request.get_json(silent=True) or {}
    errors = validate_signup(data)
    if errors:
        return jsonify({"success": False, "errors": errors}), 422

    if User.query.filter_by(email=data["email"].strip().lower()).first():
        return jsonify({"success": False, "errors": ["An account with this email already exists."]}), 409

    user = User(
        full_name=data["full_name"].strip(),
        email=data["email"].strip().lower(),
    )
    user.set_password(data["password"])
    db.session.add(user)
    db.session.commit()
    logger.info("New admin registered: %s", user.email)
    return jsonify({"success": True, "message": "Account created. Please log in."}), 201


@auth_bp.route("/login", methods=["POST"])
def login():
    data     = request.get_json(silent=True) or {}
    email    = data.get("email", "").strip().lower()
    password = data.get("password", "")
    remember = bool(data.get("remember_me", False))

    INVALID = "Invalid email or password."

    if not email or not password:
        return jsonify({"success": False, "message": INVALID}), 401

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        return jsonify({"success": False, "message": INVALID}), 401

    login_user(user, remember=remember)
    logger.info("Admin logged in: %s", user.email)
    return jsonify({"success": True, "message": "Login successful.", "user": user.to_dict()}), 200


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    return jsonify({"success": True, "message": "Logged out successfully."}), 200


@auth_bp.route("/forgot-password", methods=["POST"])
def forgot_password():
    data  = request.get_json(silent=True) or {}
    email = data.get("email", "").strip().lower()
    PRIVACY_MSG = "If that email is registered, a reset link has been sent."

    if email and is_valid_email(email):
        user = User.query.filter_by(email=email).first()
        if user:
            record = PasswordResetToken.generate_for(
                user, hours=current_app.config["RESET_TOKEN_EXPIRY_HOURS"]
            )
            log_reset_link(email, record.token, request.host_url.rstrip("/"))

    return jsonify({"success": True, "message": PRIVACY_MSG}), 200


@auth_bp.route("/reset-password", methods=["POST"])
def reset_password():
    data     = request.get_json(silent=True) or {}
    token    = data.get("token", "").strip()
    new_pass = data.get("password", "")
    confirm  = data.get("confirm_password", "")

    if not token:
        return jsonify({"success": False, "message": "Reset token is required."}), 400

    record = PasswordResetToken.query.filter_by(token=token, used=False).first()
    if not record:
        return jsonify({"success": False, "message": "Invalid or already used reset link."}), 400
    if record.is_expired():
        return jsonify({"success": False, "message": "This reset link has expired."}), 400
    if len(new_pass) < 8:
        return jsonify({"success": False, "message": "Password must be at least 8 characters."}), 422
    if new_pass != confirm:
        return jsonify({"success": False, "message": "Passwords do not match."}), 422

    record.user.set_password(new_pass)
    record.used = True
    db.session.commit()
    return jsonify({"success": True, "message": "Password reset successfully."}), 200


@auth_bp.route("/me", methods=["GET"])
def me():
    if current_user.is_authenticated:
        return jsonify({"authenticated": True, "user": current_user.to_dict()}), 200
    return jsonify({"authenticated": False}), 200