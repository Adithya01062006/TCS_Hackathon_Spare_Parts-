"""Machine Asset Management REST routes."""
from datetime import date
from flask import Blueprint, jsonify, request
from sqlalchemy import or_

from ai_models.maintenance_prioritizer import evaluate_machine_priority
from database.db import db
from models import Machine, MaintenanceRecord
from services.auth_service import roles_required, token_required

machine_bp = Blueprint("machines", __name__, url_prefix="/api/machines")

VALID_CONDITIONS = {"Optimal", "Good", "Fair", "Poor", "Critical"}
VALID_OPERATIONAL = {"Running", "Idle", "Under Maintenance", "Down"}
VALID_CRITICALITY = {"Low", "Medium", "High", "Critical"}


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    return date.fromisoformat(value)


@machine_bp.get("")
@token_required
def list_machines():
    """Retrieve machines with optional search, condition, and priority filtering."""
    search = (request.args.get("search") or "").strip()
    condition = (request.args.get("condition") or "").strip()
    priority = (request.args.get("priority") or "").strip()

    query = Machine.query
    if search:
        term = f"%{search}%"
        query = query.filter(
            or_(
                Machine.machine_code.ilike(term),
                Machine.name.ilike(term),
                Machine.machine_type.ilike(term),
                Machine.department.ilike(term),
                Machine.location.ilike(term),
            )
        )
    if condition and condition.lower() != "all":
        query = query.filter(Machine.condition_status == condition)
    if priority and priority.lower() != "all":
        query = query.filter(Machine.calculated_priority == priority)

    machines = query.order_by(Machine.priority_score.desc(), Machine.machine_code.asc()).all()
    return jsonify({"machines": [m.to_dict() for m in machines], "total": len(machines)}), 200


@machine_bp.get("/<int:machine_id>")
@token_required
def get_machine(machine_id: int):
    """Retrieve machine details and its maintenance history."""
    machine = Machine.query.get_or_404(machine_id)
    records = (
        MaintenanceRecord.query.filter_by(machine_id=machine.id)
        .order_by(MaintenanceRecord.scheduled_date.desc())
        .all()
    )
    return jsonify(
        {
            "machine": machine.to_dict(),
            "maintenance_records": [r.to_dict() for r in records],
        }
    ), 200


@machine_bp.post("")
@roles_required("engineer", "admin")
def create_machine():
    """Register a new industrial machine and compute its initial priority."""
    data = request.get_json(silent=True) or {}
    machine_code = (data.get("machine_code") or "").strip().upper()
    name = (data.get("name") or "").strip()
    machine_type = (data.get("machine_type") or "").strip()
    department = (data.get("department") or "").strip()
    location = (data.get("location") or "").strip()

    if not all([machine_code, name, machine_type, department, location]):
        return (
            jsonify(
                {
                    "error": "machine_code, name, machine_type, department, and location are required."
                }
            ),
            400,
        )

    if Machine.query.filter_by(machine_code=machine_code).first():
        return jsonify({"error": f"Machine code {machine_code} already exists."}), 409

    condition = data.get("condition_status", "Good")
    operational = data.get("operational_status", "Running")
    criticality = data.get("criticality_level", "Medium")
    if condition not in VALID_CONDITIONS:
        return jsonify({"error": "Invalid condition_status."}), 400
    if operational not in VALID_OPERATIONAL:
        return jsonify({"error": "Invalid operational_status."}), 400
    if criticality not in VALID_CRITICALITY:
        return jsonify({"error": "Invalid criticality_level."}), 400

    try:
        op_hours = max(0.0, float(data.get("operating_hours", 0)))
        interval_hours = max(1.0, float(data.get("rated_service_interval_hours", 2000)))
        since_last = max(0.0, float(data.get("hours_since_last_maintenance", 0)))
        install_date = _parse_date(data.get("installation_date"))
        last_maint = _parse_date(data.get("last_maintenance_date"))
        next_maint = _parse_date(data.get("next_scheduled_maintenance"))
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid numeric or ISO date field."}), 400

    machine = Machine(
        machine_code=machine_code,
        name=name,
        machine_type=machine_type,
        department=department,
        location=location,
        manufacturer=(data.get("manufacturer") or "").strip() or None,
        model_number=(data.get("model_number") or "").strip() or None,
        installation_date=install_date,
        operating_hours=op_hours,
        rated_service_interval_hours=interval_hours,
        hours_since_last_maintenance=since_last,
        last_maintenance_date=last_maint,
        next_scheduled_maintenance=next_maint,
        condition_status=condition,
        operational_status=operational,
        criticality_level=criticality,
        is_demo_data=False,
    )
    db.session.add(machine)
    db.session.flush()

    evaluation = evaluate_machine_priority(machine)
    machine.calculated_priority = evaluation["calculated_priority"]
    machine.priority_score = evaluation["priority_score"]
    machine.priority_explanation = evaluation["priority_explanation"]
    db.session.commit()

    return jsonify({"machine": machine.to_dict(), "message": "Machine registered."}), 201


@machine_bp.put("/<int:machine_id>")
@roles_required("engineer", "admin")
def update_machine(machine_id: int):
    """Update machine details, condition, or hours and refresh maintenance priority."""
    machine = Machine.query.get_or_404(machine_id)
    data = request.get_json(silent=True) or {}

    for field in ("name", "machine_type", "department", "location", "manufacturer", "model_number"):
        if field in data:
            val = (data[field] or "").strip()
            if field in ("name", "machine_type", "department", "location") and not val:
                return jsonify({"error": f"{field} cannot be empty."}), 400
            setattr(machine, field, val or None)

    if "condition_status" in data:
        if data["condition_status"] not in VALID_CONDITIONS:
            return jsonify({"error": "Invalid condition_status."}), 400
        machine.condition_status = data["condition_status"]

    if "operational_status" in data:
        if data["operational_status"] not in VALID_OPERATIONAL:
            return jsonify({"error": "Invalid operational_status."}), 400
        machine.operational_status = data["operational_status"]

    if "criticality_level" in data:
        if data["criticality_level"] not in VALID_CRITICALITY:
            return jsonify({"error": "Invalid criticality_level."}), 400
        machine.criticality_level = data["criticality_level"]

    try:
        if "operating_hours" in data:
            machine.operating_hours = max(0.0, float(data["operating_hours"]))
        if "rated_service_interval_hours" in data:
            machine.rated_service_interval_hours = max(
                1.0, float(data["rated_service_interval_hours"])
            )
        if "hours_since_last_maintenance" in data:
            machine.hours_since_last_maintenance = max(
                0.0, float(data["hours_since_last_maintenance"])
            )
        if "last_maintenance_date" in data:
            machine.last_maintenance_date = _parse_date(data["last_maintenance_date"])
        if "next_scheduled_maintenance" in data:
            machine.next_scheduled_maintenance = _parse_date(
                data["next_scheduled_maintenance"]
            )
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid numeric or date field."}), 400

    evaluation = evaluate_machine_priority(machine)
    machine.calculated_priority = evaluation["calculated_priority"]
    machine.priority_score = evaluation["priority_score"]
    machine.priority_explanation = evaluation["priority_explanation"]
    db.session.commit()

    return jsonify({"machine": machine.to_dict(), "message": "Machine updated."}), 200


@machine_bp.post("/<int:machine_id>/hours")
@roles_required("engineer", "admin")
def log_operating_hours(machine_id: int):
    """Increment operating hours and optionally update machine condition."""
    machine = Machine.query.get_or_404(machine_id)
    data = request.get_json(silent=True) or {}

    try:
        added_hours = float(data.get("added_hours", 0))
    except (TypeError, ValueError):
        return jsonify({"error": "added_hours must be numeric."}), 400

    if added_hours <= 0:
        return jsonify({"error": "added_hours must be greater than 0."}), 400

    machine.operating_hours = float(machine.operating_hours or 0) + added_hours
    machine.hours_since_last_maintenance = (
        float(machine.hours_since_last_maintenance or 0) + added_hours
    )

    if "condition_status" in data and data["condition_status"] in VALID_CONDITIONS:
        machine.condition_status = data["condition_status"]

    evaluation = evaluate_machine_priority(machine)
    machine.calculated_priority = evaluation["calculated_priority"]
    machine.priority_score = evaluation["priority_score"]
    machine.priority_explanation = evaluation["priority_explanation"]
    db.session.commit()

    return jsonify(
        {"machine": machine.to_dict(), "message": f"Logged +{added_hours} operating hours."}
    ), 200
