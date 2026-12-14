"""AI Forecasting, Prioritization, and Recommendations REST routes."""
from flask import Blueprint, jsonify, request

from ai_models import (
    forecast_all_parts,
    forecast_spare_part,
    generate_recommendations,
    recalculate_all_machine_priorities,
)
from database.db import db
from models import DemandPrediction, Recommendation, SparePart
from services.auth_service import roles_required, token_required

ai_bp = Blueprint("ai", __name__, url_prefix="/api/ai")

VALID_REC_STATUSES = {"Active", "Acknowledged", "Resolved", "Dismissed"}


@ai_bp.get("/predictions")
@roles_required("engineer", "admin")
def list_predictions():
    """Return persisted demand predictions across 7, 30, and 90-day horizons."""
    horizon = request.args.get("horizon_days", type=int)
    part_id = request.args.get("spare_part_id", type=int)

    query = DemandPrediction.query
    if horizon in (7, 30, 90):
        query = query.filter_by(horizon_days=horizon)
    if part_id:
        query = query.filter_by(spare_part_id=part_id)

    preds = query.order_by(DemandPrediction.predicted_demand.desc()).all()
    return jsonify({"predictions": [p.to_dict() for p in preds]}), 200


@ai_bp.post("/predict-demand")
@roles_required("engineer", "admin")
def run_demand_prediction():
    """Run Scikit-learn demand prediction for one spare part or all parts."""
    data = request.get_json(silent=True) or {}
    part_id = data.get("spare_part_id")

    if part_id:
        part = SparePart.query.get_or_404(int(part_id))
        DemandPrediction.query.filter_by(spare_part_id=part.id).delete()
        db.session.commit()
        result = forecast_spare_part(part, persist=True)
        return jsonify({"forecast": result}), 200

    results = forecast_all_parts(persist=True)
    return jsonify(
        {
            "forecasts": results,
            "count": len(results),
            "message": "Batch demand forecasting completed.",
        }
    ), 200


@ai_bp.get("/predict-demand/<int:part_id>")
@roles_required("engineer", "admin")
def get_part_forecast_detail(part_id: int):
    """Run live forecast for a specific spare part with daily chart series (non-destructive)."""
    part = SparePart.query.get_or_404(part_id)
    detail = forecast_spare_part(part, persist=False)
    return jsonify({"forecast": detail}), 200


@ai_bp.post("/prioritize-maintenance")
@token_required
def run_maintenance_prioritization():
    """Recalculate AI maintenance priority scores and explanations for all machines."""
    results = recalculate_all_machine_priorities(persist=True)
    return jsonify(
        {
            "priorities": results,
            "count": len(results),
            "message": "Maintenance prioritization updated.",
        }
    ), 200


@ai_bp.get("/recommendations")
@token_required
def list_recommendations():
    """Retrieve AI-generated recommendations with optional status/severity filtering."""
    status = (request.args.get("status") or "").strip()
    rec_type = (request.args.get("type") or "").strip()
    severity = (request.args.get("severity") or "").strip()

    query = Recommendation.query
    if status and status.lower() != "all":
        query = query.filter_by(status=status)
    if rec_type and rec_type.lower() != "all":
        query = query.filter_by(recommendation_type=rec_type)
    if severity and severity.lower() != "all":
        query = query.filter_by(severity=severity)

    recs = query.order_by(Recommendation.created_at.desc()).all()
    return jsonify({"recommendations": [r.to_dict() for r in recs]}), 200


@ai_bp.post("/recommendations/generate")
@token_required
def trigger_recommendations():
    """Re-run AI forecasts, maintenance priorities, and generate fresh recommendations."""
    forecast_all_parts(persist=True)
    recs = generate_recommendations(replace_active=True)
    return jsonify(
        {
            "recommendations": recs,
            "count": len(recs),
            "message": "AI analysis complete. Recommendations refreshed.",
        }
    ), 200


@ai_bp.patch("/recommendations/<int:rec_id>")
@token_required
def update_recommendation_status(rec_id: int):
    """Update status of a recommendation (Active, Acknowledged, Resolved, Dismissed)."""
    rec = Recommendation.query.get_or_404(rec_id)
    data = request.get_json(silent=True) or {}
    new_status = (data.get("status") or "").strip()

    if new_status not in VALID_REC_STATUSES:
        return jsonify({"error": "Invalid recommendation status."}), 400

    rec.status = new_status
    db.session.commit()
    return jsonify({"recommendation": rec.to_dict()}), 200
