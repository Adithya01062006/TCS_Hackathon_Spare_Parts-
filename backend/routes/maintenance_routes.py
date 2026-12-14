"""Maintenance Records and Prioritization REST routes."""
from datetime import date, datetime, timezone
from flask import Blueprint, g, jsonify, request
from sqlalchemy import desc

from ai_models.maintenance_prioritizer import (
    evaluate_machine_priority,
    recalculate_all_machine_priorities,
)
from database.db import db
from models import (
    HistoricalDemand,
    InventoryTransaction,
    Machine,
    MaintenanceRecord,
    SparePart,
)
from services.auth_service import roles_required, token_required

maintenance_bp = Blueprint("maintenance", __name__, url_prefix="/api/maintenance")

VALID_TYPES = {"Preventive", "Corrective", "Emergency", "Inspection"}
VALID_STATUSES = {"Scheduled", "In Progress", "Completed", "Overdue", "Cancelled"}


@maintenance_bp.get("/records")
@roles_required("engineer", "admin")
def list_records():
    """Retrieve maintenance records with optional machine and status filters."""
    machine_id = request.args.get("machine_id", type=int)
    status = (request.args.get("status") or "").strip()
    m_type = (request.args.get("maintenance_type") or "").strip()

    query = MaintenanceRecord.query
    if machine_id:
        query = query.filter_by(machine_id=machine_id)
    if status and status.lower() != "all":
        query = query.filter_by(status=status)
    if m_type and m_type.lower() != "all":
        query = query.filter_by(maintenance_type=m_type)

    records = query.order_by(desc(MaintenanceRecord.scheduled_date)).all()
    return jsonify({"records": [r.to_dict() for r in records]}), 200


@maintenance_bp.post("/records")
@roles_required("engineer", "admin")
def create_record():
    """Create a maintenance record, optionally consume spare part, and refresh priority."""
    data = request.get_json(silent=True) or {}
    machine_id = data.get("machine_id")
    m_type = (data.get("maintenance_type") or "").strip()
    status = (data.get("status") or "Scheduled").strip()
    description = (data.get("description") or "").strip()

    machine = Machine.query.get(machine_id)
    if not machine:
        return jsonify({"error": "Valid machine_id is required."}), 400
    if m_type not in VALID_TYPES:
        return jsonify({"error": "Invalid maintenance_type."}), 400
    if status not in VALID_STATUSES:
        return jsonify({"error": "Invalid status."}), 400
    if not description:
        return jsonify({"error": "description is required."}), 400

    try:
        scheduled_date = date.fromisoformat(
            data.get("scheduled_date") or date.today().isoformat()
        )
        completed_date = (
            date.fromisoformat(data["completed_date"])
            if data.get("completed_date")
            else None
        )
        downtime_hours = max(0.0, float(data.get("downtime_hours", 0)))
        cost = max(0.0, float(data.get("cost", 0)))
        part_qty = max(0, int(data.get("part_quantity_used", 0)))
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid date or numeric field."}), 400

    spare_part_id = data.get("spare_part_id") or None
    part = None
    if spare_part_id:
        part = SparePart.query.get(spare_part_id)
        if not part:
            return jsonify({"error": "Referenced spare_part_id not found."}), 404
        if status == "Completed" and part_qty > 0:
            if part.current_stock < part_qty:
                return (
                    jsonify(
                        {
                            "error": f"Insufficient stock for {part.part_number} ({part.current_stock} available)."
                        }
                    ),
                    400,
                )
            prev = part.current_stock
            part.current_stock -= part_qty
            db.session.add(
                InventoryTransaction(
                    spare_part_id=part.id,
                    machine_id=machine.id,
                    user_id=g.current_user.id,
                    transaction_type="OUT",
                    quantity=part_qty,
                    previous_stock=prev,
                    new_stock=part.current_stock,
                    reference_number=f"MAINT-{machine.machine_code}",
                    notes=f"Used during {m_type} maintenance",
                    transaction_date=datetime.now(timezone.utc),
                )
            )
            hist_today = HistoricalDemand.query.filter_by(
                spare_part_id=part.id, demand_date=date.today()
            ).first()
            if hist_today:
                hist_today.quantity_used += part_qty
                hist_today.maintenance_events_count += 1
                hist_today.data_source = "recorded"
            else:
                db.session.add(
                    HistoricalDemand(
                        spare_part_id=part.id,
                        demand_date=date.today(),
                        quantity_used=part_qty,
                        machine_operating_hours=float(machine.operating_hours or 0),
                        maintenance_events_count=1,
                        data_source="recorded",
                    )
                )

    is_breakdown = bool(data.get("is_breakdown", m_type == "Emergency"))
    record = MaintenanceRecord(
        machine_id=machine.id,
        spare_part_id=spare_part_id,
        part_quantity_used=part_qty,
        performed_by_user_id=g.current_user.id,
        maintenance_type=m_type,
        status=status,
        scheduled_date=scheduled_date,
        completed_date=completed_date or (date.today() if status == "Completed" else None),
        operating_hours_at_service=machine.operating_hours,
        downtime_hours=downtime_hours,
        cost=cost,
        is_breakdown=is_breakdown,
        description=description,
        technician_notes=(data.get("technician_notes") or "").strip() or None,
        is_demo_data=False,
    )
    db.session.add(record)

    if status == "Completed":
        machine.last_maintenance_date = record.completed_date or date.today()
        machine.hours_since_last_maintenance = 0.0
        if machine.operational_status == "Under Maintenance":
            machine.operational_status = "Running"
    elif status == "In Progress":
        machine.operational_status = "Under Maintenance"

    db.session.flush()
    evaluation = evaluate_machine_priority(machine)
    machine.calculated_priority = evaluation["calculated_priority"]
    machine.priority_score = evaluation["priority_score"]
    machine.priority_explanation = evaluation["priority_explanation"]

    db.session.commit()
    return jsonify({"record": record.to_dict(), "machine": machine.to_dict()}), 201


@maintenance_bp.put("/records/<int:record_id>")
@roles_required("engineer", "admin")
def update_record(record_id: int):
    """Update a maintenance schedule/record status and recalculate machine priority."""
    record = MaintenanceRecord.query.get_or_404(record_id)
    data = request.get_json(silent=True) or {}

    if "status" in data:
        if data["status"] not in VALID_STATUSES:
            return jsonify({"error": "Invalid maintenance status."}), 400
        record.status = data["status"]
        if record.status == "Completed" and not record.completed_date:
            record.completed_date = date.today()
            record.machine.last_maintenance_date = record.completed_date
            record.machine.hours_since_last_maintenance = 0.0
            if record.machine.operational_status == "Under Maintenance":
                record.machine.operational_status = "Running"

    if "scheduled_date" in data and data["scheduled_date"]:
        try:
            record.scheduled_date = date.fromisoformat(data["scheduled_date"])
        except ValueError:
            return jsonify({"error": "Invalid scheduled_date format."}), 400

    if "technician_notes" in data:
        record.technician_notes = (data["technician_notes"] or "").strip() or None
    if "description" in data and (data["description"] or "").strip():
        record.description = data["description"].strip()
    if "downtime_hours" in data:
        record.downtime_hours = max(0.0, float(data["downtime_hours"]))
    if "cost" in data:
        record.cost = max(0.0, float(data["cost"]))

    evaluation = evaluate_machine_priority(record.machine)
    record.machine.calculated_priority = evaluation["calculated_priority"]
    record.machine.priority_score = evaluation["priority_score"]
    record.machine.priority_explanation = evaluation["priority_explanation"]
    db.session.commit()

    return jsonify({"record": record.to_dict(), "machine": record.to_dict()}), 200


@maintenance_bp.get("/priorities")
@roles_required("engineer", "admin")
def get_priorities():
    """Return all machines ranked by calculated maintenance priority with explanations."""
    evaluations = recalculate_all_machine_priorities(persist=True)
    machines_by_id = {m.id: m.to_dict() for m in Machine.query.all()}
    enriched = []
    for ev in evaluations:
        machine_dict = machines_by_id.get(ev["machine_id"], {})
        enriched.append({**machine_dict, **ev})
    return jsonify({"priorities": enriched}), 200


@maintenance_bp.post("/priorities/recalculate")
@roles_required("engineer", "admin")
def trigger_recalculate_priorities():
    """Force recalculation of all machine maintenance priorities."""
    evaluations = recalculate_all_machine_priorities(persist=True)
    return jsonify(
        {"priorities": evaluations, "message": "Maintenance priorities recalculated."}
    ), 200
