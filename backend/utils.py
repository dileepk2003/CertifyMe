import re
import logging

logger = logging.getLogger(__name__)


def is_valid_email(email):
    pattern = r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$"
    return bool(re.match(pattern, email.strip()))


def validate_signup(data):
    errors = []
    if not data.get("full_name", "").strip():
        errors.append("Full name is required.")
    if not data.get("email", "").strip():
        errors.append("Email is required.")
    elif not is_valid_email(data["email"]):
        errors.append("Email format is invalid.")
    if not data.get("password", ""):
        errors.append("Password is required.")
    elif len(data["password"]) < 8:
        errors.append("Password must be at least 8 characters.")
    if data.get("password") != data.get("confirm_password"):
        errors.append("Passwords do not match.")
    return errors


def validate_opportunity(data):
    errors = []
    required = ["name", "category", "duration", "start_date",
                "description", "skills_to_gain", "future_opportunities"]
    for field in required:
        value = data.get(field, "")
        if not value or not str(value).strip():
            errors.append(f"{field.replace('_', ' ').title()} is required.")

    if data.get("max_applicants"):
        try:
            val = int(data["max_applicants"])
            if val <= 0:
                errors.append("Maximum applicants must be a positive number.")
        except (ValueError, TypeError):
            errors.append("Maximum applicants must be a valid number.")
    return errors


def log_reset_link(email, token, base_url):
    link = f"{base_url}/reset-password?token={token}"
    logger.info("PASSWORD RESET LINK for %s: %s", email, link)
    print(f"\n[RESET LINK] {email} -> {link}\n")