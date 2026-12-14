"""Explainable Maintenance Prioritization Engine."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from database.db import db
from models import Machine, MaintenanceRecord


CONDITION_WEIGHTS = {
    "Optimal": 0.0,
    "Good": 8.0,
    "Fair": 18.0,
    "Poor": 28.0,
    "Critical": 36.0,
}

OPERATIONAL_WEIGHTS = {
    "Running": 0.0,
    "Idle": 0.0,
    "Under Maintenance": 10.0,
    "Down": 25.0,
}

CRITICALITY_MULTIPLIER = {
    "Low": 0.85,
    "Medium": 1.0,
    "High": 1.12,
    "Critical": 1.22,
}


def evaluate_machine_priority(machine: Machine) -> dict[str, Any]:
    """
    Calculate an explainable maintenance priority score (0-100) and classification
    ('Critical', 'High', 'Medium', 'Low') from operating hours, maintenance records,
    breakdown history, and reported machine condition.
    """
    today = date.today()
    reasons: list[str] = []
    score = 0.0

    # 1. Service interval utilization (up to 30 pts)
    interval = max(float(machine.rated_service_interval_hours or 2000.0), 1.0)
    hours_since = float(machine.hours_since_last_maintenance or 0.0)
    utilization = hours_since / interval

    if utilization >= 1.15:
        pts = 30.0
        reasons.append(
            f"Service interval exceeded at {utilization * 100:.0f}% ({hours_since:.0f}/{interval:.0f} hrs)"
        )
    elif utilization >= 0.95:
        pts = 24.0
        reasons.append(
            f"Approaching/at service limit ({utilization * 100:.0f}% of {interval:.0f} hr interval)"
        )
    elif utilization >= 0.75:
        pts = 15.0
        reasons.append(
            f"High interval utilization ({utilization * 100:.0f}% since last maintenance)"
        )
    else:
        pts = round(utilization * 12.0, 2)
    score += pts

    # 2. Reported condition & operational status (up to 36 + 25 pts, capped carefully)
    cond_pts = CONDITION_WEIGHTS.get(machine.condition_status, 10.0)
    score += cond_pts
    if machine.condition_status in ("Poor", "Critical", "Fair"):
        reasons.append(f"Reported condition is {machine.condition_status}")

    op_pts = OPERATIONAL_WEIGHTS.get(machine.operational_status, 0.0)
    score += op_pts
    if machine.operational_status in ("Down", "Under Maintenance"):
        reasons.append(f"Operational status is {machine.operational_status}")

    # 3. Breakdown & maintenance record history (last 180 days)
    records = MaintenanceRecord.query.filter_by(machine_id=machine.id).all()
    cutoff_180 = today - timedelta(days=180)

    recent_breakdowns = [
        r
        for r in records
        if (r.is_breakdown or r.maintenance_type == "Emergency")
        and r.scheduled_date >= cutoff_180
    ]
    overdue_tasks = [
        r
        for r in records
        if r.status == "Overdue"
        or (r.status in ("Scheduled", "In Progress") and r.scheduled_date < today)
    ]
    pending_tasks = [
        r for r in records if r.status in ("Scheduled", "In Progress") and r.scheduled_date >= today
    ]

    if recent_breakdowns:
        bd_pts = min(len(recent_breakdowns) * 8.0, 20.0)
        score += bd_pts
        reasons.append(
            f"{len(recent_breakdowns)} breakdown/emergency event(s) in the last 180 days"
        )

    if overdue_tasks:
        ov_pts = min(len(overdue_tasks) * 10.0, 20.0)
        score += ov_pts
        reasons.append(f"{len(overdue_tasks)} overdue maintenance work order(s)")

    # 4. Time since last maintenance
    if machine.last_maintenance_date:
        days_since_maint = (today - machine.last_maintenance_date).days
        if days_since_maint > 120:
            score += 8.0
            reasons.append(f"{days_since_maint} days elapsed since last recorded maintenance")
    else:
        score += 6.0
        reasons.append("No prior completed maintenance date recorded")

    # 5. Business criticality adjustment
    mult = CRITICALITY_MULTIPLIER.get(machine.criticality_level, 1.0)
    score = min(100.0, round(score * mult, 2))
    if machine.criticality_level in ("High", "Critical"):
        reasons.append(f"Asset criticality rated {machine.criticality_level}")

    if score >= 75.0:
        priority = "Critical"
    elif score >= 50.0:
        priority = "High"
    elif score >= 25.0:
        priority = "Medium"
    else:
        priority = "Low"

    if not reasons:
        reasons.append(
            f"Operating within normal parameters ({utilization * 100:.0f}% interval used, condition {machine.condition_status})"
        )

    explanation = "; ".join(reasons) + "."

    return {
        "machine_id": machine.id,
        "machine_code": machine.machine_code,
        "name": machine.name,
        "calculated_priority": priority,
        "priority_score": score,
        "priority_explanation": explanation,
        "factors": {
            "service_interval_utilization_pct": round(utilization * 100.0, 1),
            "condition_status": machine.condition_status,
            "operational_status": machine.operational_status,
            "criticality_level": machine.criticality_level,
            "recent_breakdowns_180d": len(recent_breakdowns),
            "overdue_maintenance_count": len(overdue_tasks),
            "pending_maintenance_count": len(pending_tasks),
            "total_maintenance_records": len(records),
        },
        "data_sufficiency_note": (
            "Priority is computed transparently from operating hours, condition, and recorded maintenance history. "
            "Exact mechanical failure prediction requires continuous sensor/telemetry data and larger failure histories."
        ),
    }


def recalculate_all_machine_priorities(persist: bool = True) -> list[dict[str, Any]]:
    """Recalculate and optionally persist priorities for all machines."""
    machines = Machine.query.all()
    results = []
    for machine in machines:
        evaluation = evaluate_machine_priority(machine)
        if persist:
            machine.calculated_priority = evaluation["calculated_priority"]
            machine.priority_score = evaluation["priority_score"]
            machine.priority_explanation = evaluation["priority_explanation"]
        results.append(evaluation)

    if persist:
        db.session.commit()

    results.sort(key=lambda item: item["priority_score"], reverse=True)
    return results
