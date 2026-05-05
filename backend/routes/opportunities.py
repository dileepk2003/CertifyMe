import logging
from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user

from backend.extensions import db
from backend.models import Opportunity
from backend.utils import validate_opportunity

opp_bp = Blueprint("opportunities", __name__, url_prefix="/api/opportunities")
logger = logging.getLogger(__name__)


def _get_owned(opp_id):
    opp = Opportunity.query.get(opp_id)
    if not opp or opp.owner_id != current_user.id:
        return None, (jsonify({"success": False, "message": "Opportunity not found."}), 404)
    return opp, None


@opp_bp.route("", methods=["GET"])
@login_required
def list_opportunities():
    opps = (Opportunity.query
            .filter_by(owner_id=current_user.id)
            .order_by(Opportunity.created_at.desc())
            .all())
    return jsonify({"success": True, "opportunities": [o.to_dict() for o in opps], "count": len(opps)}), 200


@opp_bp.route("", methods=["POST"])
@login_required
def create_opportunity():
    data = request.get_json(silent=True) or {}
    errors = validate_opportunity(data)
    if errors:
        return jsonify({"success": False, "errors": errors}), 422

    max_app = int(data["max_applicants"]) if data.get("max_applicants") else None

    opp = Opportunity(
        owner_id             = current_user.id,
        name                 = data["name"].strip(),
        category             = data["category"].strip(),
        duration             = data["duration"].strip(),
        start_date           = data["start_date"].strip(),
        description          = data["description"].strip(),
        skills_to_gain       = data["skills_to_gain"].strip(),
        future_opportunities = data["future_opportunities"].strip(),
        max_applicants       = max_app,
    )
    db.session.add(opp)
    db.session.commit()
    return jsonify({"success": True, "opportunity": opp.to_dict()}), 201


@opp_bp.route("/<int:opp_id>", methods=["GET"])
@login_required
def get_opportunity(opp_id):
    opp, err = _get_owned(opp_id)
    if err: return err
    return jsonify({"success": True, "opportunity": opp.to_dict()}), 200


@opp_bp.route("/<int:opp_id>", methods=["PUT"])
@login_required
def update_opportunity(opp_id):
    opp, err = _get_owned(opp_id)
    if err: return err

    data = request.get_json(silent=True) or {}
    errors = validate_opportunity(data)
    if errors:
        return jsonify({"success": False, "errors": errors}), 422

    opp.name                 = data["name"].strip()
    opp.category             = data["category"].strip()
    opp.duration             = data["duration"].strip()
    opp.start_date           = data["start_date"].strip()
    opp.description          = data["description"].strip()
    opp.skills_to_gain       = data["skills_to_gain"].strip()
    opp.future_opportunities = data["future_opportunities"].strip()
    opp.max_applicants       = int(data["max_applicants"]) if data.get("max_applicants") else None

    db.session.commit()
    return jsonify({"success": True, "opportunity": opp.to_dict()}), 200


@opp_bp.route("/<int:opp_id>", methods=["DELETE"])
@login_required
def delete_opportunity(opp_id):
    opp, err = _get_owned(opp_id)
    if err: return err
    db.session.delete(opp)
    db.session.commit()
    return jsonify({"success": True, "message": "Opportunity deleted."}), 200