"""AI Recommendations Generator combining inventory, forecasts, and maintenance state."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from database.db import db
from models import (
    DemandPrediction,
    Machine,
    MaintenanceRecord,
    Recommendation,
    SparePart,
)
from ai_models.maintenance_prioritizer import recalculate_all_machine_priorities


def generate_recommendations(replace_active: bool = True) -> list[dict[str, Any]]:
    """Generate actionable recommendations grounded in DB state and ML forecasts."""
    recalculate_all_machine_priorities(persist=True)

    if replace_active:
        Recommendation.query.filter_by(status="Active").delete()
        db.session.commit()

    created: list[Recommendation] = []
    today = date.today()

    # Latest 30-day and 90-day predictions per spare part
    preds_30 = {
        p.spare_part_id: p
        for p in DemandPrediction.query.filter_by(horizon_days=30)
        .order_by(DemandPrediction.prediction_date.asc())
        .all()
    }
    preds_90 = {
        p.spare_part_id: p
        for p in DemandPrediction.query.filter_by(horizon_days=90)
        .order_by(DemandPrediction.prediction_date.asc())
        .all()
    }

    parts = SparePart.query.all()
    for part in parts:
        p30 = preds_30.get(part.id)
        p90 = preds_90.get(part.id)
        pred_30_qty = float(p30.predicted_demand) if p30 else 0.0
        pred_90_qty = float(p90.predicted_demand) if p90 else 0.0
        unit_cost = float(part.unit_cost or 0)
        is_demo = bool(part.is_demo_data)

        # 1. Reorder Spare Parts
        if part.current_stock <= part.reorder_point or (
            p30 and p30.suggested_reorder_qty > 0 and part.current_stock < pred_30_qty
        ):
            qty_needed = (
                p30.suggested_reorder_qty
                if p30 and p30.suggested_reorder_qty > 0
                else max(part.maximum_stock - part.current_stock, part.minimum_stock)
            )
            severity = "Critical" if part.current_stock <= part.minimum_stock else "High"
            rec = Recommendation(
                recommendation_type="REORDER_PART",
                severity=severity,
                title=f"Reorder {part.name} ({part.part_number})",
                description=(
                    f"Current stock ({part.current_stock} {part.unit_of_measure}) is below reorder threshold "
                    f"({part.reorder_point}) against 30-day predicted demand of {pred_30_qty:.1f}."
                ),
                rationale=(
                    f"Lead time is {part.lead_time_days} days; minimum safety stock is {part.minimum_stock}. "
                    f"Suggested order of {qty_needed} {part.unit_of_measure} prevents maintenance stockouts."
                ),
                spare_part_id=part.id,
                suggested_action=f"Place purchase order for {qty_needed} {part.unit_of_measure} from {part.supplier_name or 'approved supplier'}",
                estimated_cost_impact=round(qty_needed * unit_cost, 2),
                status="Active",
                is_demo_data=is_demo,
            )
            db.session.add(rec)
            created.append(rec)
            continue

        # 2. Monitor Low-Stock / Forecasted Dip
        projected_after_30 = part.current_stock - pred_30_qty
        if p30 and projected_after_30 <= part.minimum_stock:
            rec = Recommendation(
                recommendation_type="MONITOR_STOCK",
                severity="Medium",
                title=f"Monitor Stock Level for {part.name} ({part.part_number})",
                description=(
                    f"Stock ({part.current_stock}) is currently adequate, but 30-day demand forecast "
                    f"({pred_30_qty:.1f}) will bring inventory near/below minimum ({part.minimum_stock})."
                ),
                rationale=(
                    f"Projected post-30-day balance is {projected_after_30:.1f} {part.unit_of_measure}. "
                    "Prepare supplier quote ahead of lead time."
                ),
                spare_part_id=part.id,
                suggested_action="Review consumption trend weekly and prepare replenishment RFQ",
                estimated_cost_impact=round(part.minimum_stock * unit_cost, 2),
                status="Active",
                is_demo_data=is_demo,
            )
            db.session.add(rec)
            created.append(rec)

        # 3. Avoid Unnecessary Inventory Purchases (Overstock)
        if part.current_stock > part.maximum_stock and (
            not p90 or pred_90_qty < part.current_stock * 0.35
        ):
            excess = part.current_stock - part.maximum_stock
            rec = Recommendation(
                recommendation_type="AVOID_OVERSTOCK",
                severity="Low",
                title=f"Hold Purchases on Overstocked {part.name} ({part.part_number})",
                description=(
                    f"Current inventory ({part.current_stock}) exceeds maximum threshold ({part.maximum_stock}), "
                    f"while 90-day predicted demand is only {pred_90_qty:.1f} {part.unit_of_measure}."
                ),
                rationale=(
                    f"Holding {excess} excess units ties up ${excess * unit_cost:,.2f} in working capital "
                    "with low forecasted consumption."
                ),
                spare_part_id=part.id,
                suggested_action="Freeze new purchase orders until stock normalizes below reorder point",
                estimated_cost_impact=round(-excess * unit_cost, 2),
                status="Active",
                is_demo_data=is_demo,
            )
            db.session.add(rec)
            created.append(rec)

    # 4 & 5. Machine Maintenance & Immediate Attention
    machines = Machine.query.all()
    for machine in machines:
        upcoming_maint = MaintenanceRecord.query.filter(
            MaintenanceRecord.machine_id == machine.id,
            MaintenanceRecord.status.in_(["Scheduled", "In Progress"]),
            MaintenanceRecord.scheduled_date <= today + timedelta(days=14),
        ).first()

        if machine.calculated_priority == "Critical" or machine.operational_status == "Down":
            rec = Recommendation(
                recommendation_type="IMMEDIATE_ATTENTION",
                severity="Critical",
                title=f"Immediate Attention Required: {machine.name} ({machine.machine_code})",
                description=(
                    f"Machine rated {machine.calculated_priority} priority (score {float(machine.priority_score):.1f}/100), "
                    f"condition '{machine.condition_status}', status '{machine.operational_status}'."
                ),
                rationale=machine.priority_explanation or "High operational risk detected.",
                machine_id=machine.id,
                suggested_action="Dispatch maintenance crew immediately and verify critical spare parts availability",
                estimated_cost_impact=1500.0,
                status="Active",
                is_demo_data=bool(machine.is_demo_data),
            )
            db.session.add(rec)
            created.append(rec)
        elif machine.calculated_priority == "High" and not upcoming_maint:
            rec = Recommendation(
                recommendation_type="SCHEDULE_MAINTENANCE",
                severity="High",
                title=f"Schedule Preventive Maintenance: {machine.name} ({machine.machine_code})",
                description=(
                    f"High-priority machine ({float(machine.priority_score):.1f}/100) has no preventive service "
                    "scheduled within the next 14 days."
                ),
                rationale=machine.priority_explanation or "Operating hours approaching service threshold.",
                machine_id=machine.id,
                suggested_action="Schedule preventive maintenance window within 7 days and reserve spare parts",
                estimated_cost_impact=650.0,
                status="Active",
                is_demo_data=bool(machine.is_demo_data),
            )
            db.session.add(rec)
            created.append(rec)

    db.session.commit()
    return [r.to_dict() for r in created]
