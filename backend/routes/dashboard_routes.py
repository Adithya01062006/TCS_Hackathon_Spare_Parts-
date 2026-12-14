"""Role-tailored Dashboard summary REST route."""
from collections import defaultdict
from flask import Blueprint, g, jsonify
from sqlalchemy import desc

from models import (
    DemandPrediction,
    HistoricalDemand,
    InventoryTransaction,
    Machine,
    MaintenanceRecord,
    PurchaseRequest,
    Recommendation,
    SparePart,
    User,
)
from services.auth_service import token_required

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api/dashboard")


@dashboard_bp.get("/summary")
@token_required
def get_dashboard_summary():
    """Return role-focused KPIs, charts, purchase request stats, and notifications."""
    role = g.current_user.role
    machines = Machine.query.all()
    parts = SparePart.query.all()
    maint_records = MaintenanceRecord.query.order_by(desc(MaintenanceRecord.created_at)).all()
    active_recs = (
        Recommendation.query.filter_by(status="Active")
        .order_by(desc(Recommendation.created_at))
        .limit(8)
        .all()
    )
    recent_txs = (
        InventoryTransaction.query.order_by(desc(InventoryTransaction.transaction_date))
        .limit(8)
        .all()
    )

    pr_query = PurchaseRequest.query
    if role == "engineer":
        pr_query = pr_query.filter_by(requested_by_user_id=g.current_user.id)
    purchase_requests = pr_query.order_by(desc(PurchaseRequest.created_at)).all()

    total_machines = len(machines)
    critical_machines = sum(1 for m in machines if m.calculated_priority == "Critical")
    total_spare_parts = len(parts)
    available_inventory_units = sum(p.current_stock for p in parts)
    total_inventory_value = round(
        sum(p.current_stock * float(p.unit_cost or 0) for p in parts), 2
    )
    low_stock_parts = [p for p in parts if p.current_stock <= p.reorder_point]
    pending_maintenance = sum(
        1 for r in maint_records if r.status in ("Scheduled", "In Progress", "Overdue")
    )

    pending_prs = sum(1 for pr in purchase_requests if pr.status == "Pending")
    approved_prs = sum(1 for pr in purchase_requests if pr.status == "Approved")
    ordered_prs = sum(1 for pr in purchase_requests if pr.status == "Ordered")
    total_users = User.query.count() if role == "admin" else None

    preds_30 = DemandPrediction.query.filter_by(horizon_days=30).all()
    preds_7 = DemandPrediction.query.filter_by(horizon_days=7).all()
    preds_90 = DemandPrediction.query.filter_by(horizon_days=90).all()

    predicted_demand_30d = round(sum(float(p.predicted_demand or 0) for p in preds_30), 2)
    predicted_demand_7d = round(sum(float(p.predicted_demand or 0) for p in preds_7), 2)
    predicted_demand_90d = round(sum(float(p.predicted_demand or 0) for p in preds_90), 2)

    category_map = defaultdict(lambda: {"stock": 0, "value": 0.0, "parts_count": 0})
    for p in parts:
        category_map[p.category]["stock"] += p.current_stock
        category_map[p.category]["value"] += p.current_stock * float(p.unit_cost or 0)
        category_map[p.category]["parts_count"] += 1

    inventory_distribution = [
        {
            "category": cat,
            "stock_units": vals["stock"],
            "inventory_value": round(vals["value"], 2),
            "parts_count": vals["parts_count"],
        }
        for cat, vals in sorted(category_map.items())
    ]

    priority_counts = {"Critical": 0, "High": 0, "Medium": 0, "Low": 0}
    for m in machines:
        priority_counts[m.calculated_priority] = (
            priority_counts.get(m.calculated_priority, 0) + 1
        )
    maintenance_priority_chart = [
        {"priority": level, "count": count} for level, count in priority_counts.items()
    ]

    top_forecasts = sorted(
        preds_30, key=lambda p: float(p.predicted_demand or 0), reverse=True
    )[:8]
    p7_map = {p.spare_part_id: float(p.predicted_demand or 0) for p in preds_7}
    p90_map = {p.spare_part_id: float(p.predicted_demand or 0) for p in preds_90}
    demand_forecast_chart = [
        {
            "part_number": p.spare_part.part_number if p.spare_part else str(p.spare_part_id),
            "part_name": p.spare_part.name if p.spare_part else "Part",
            "current_stock": p.spare_part.current_stock if p.spare_part else 0,
            "demand_7d": round(p7_map.get(p.spare_part_id, 0), 1),
            "demand_30d": round(float(p.predicted_demand or 0), 1),
            "demand_90d": round(p90_map.get(p.spare_part_id, 0), 1),
        }
        for p in top_forecasts
    ]

    recent_activities = []
    if role in ("admin", "inventory_manager"):
        for tx in recent_txs[:5]:
            recent_activities.append(
                {
                    "id": f"tx-{tx.id}",
                    "kind": "inventory",
                    "title": f"{tx.transaction_type} {tx.quantity} units - {tx.spare_part.name if tx.spare_part else 'Part'}",
                    "subtitle": tx.notes or f"Stock: {tx.previous_stock} -> {tx.new_stock}",
                    "timestamp": tx.transaction_date.isoformat() if tx.transaction_date else None,
                }
            )
    if role in ("admin", "engineer"):
        for mr in maint_records[:5]:
            recent_activities.append(
                {
                    "id": f"mr-{mr.id}",
                    "kind": "maintenance",
                    "title": f"{mr.maintenance_type} ({mr.status}) - {mr.machine.name if mr.machine else 'Machine'}",
                    "subtitle": mr.description,
                    "timestamp": mr.created_at.isoformat() if mr.created_at else None,
                }
            )
    for pr in purchase_requests[:4]:
        recent_activities.append(
            {
                "id": f"pr-{pr.id}",
                "kind": "purchase_request",
                "title": f"{pr.request_number} ({pr.status}) - {pr.spare_part.name if pr.spare_part else 'Part'}",
                "subtitle": f"Qty: {pr.requested_quantity} • {pr.urgency} urgency",
                "timestamp": pr.created_at.isoformat() if pr.created_at else None,
            }
        )
    recent_activities.sort(key=lambda x: x["timestamp"] or "", reverse=True)

    # Simple role-relevant notifications
    notifications = []
    if role == "admin":
        if pending_prs > 0:
            notifications.append(
                {
                    "id": "notif-pr",
                    "severity": "High",
                    "title": f"{pending_prs} Purchase Request(s) Pending Approval",
                    "description": "Review and approve spare parts purchase requests from engineers.",
                }
            )
        for rec in active_recs[:5]:
            notifications.append(
                {
                    "id": f"rec-{rec.id}",
                    "severity": rec.severity,
                    "title": rec.title,
                    "description": rec.description,
                }
            )
    elif role == "engineer":
        for m in sorted(machines, key=lambda x: float(x.priority_score or 0), reverse=True):
            if m.calculated_priority in ("Critical", "High"):
                notifications.append(
                    {
                        "id": f"m-{m.id}",
                        "severity": m.calculated_priority,
                        "title": f"{m.machine_code} — {m.name} ({m.calculated_priority})",
                        "description": m.priority_explanation or f"Condition: {m.condition_status}",
                    }
                )
    elif role == "inventory_manager":
        if pending_prs + approved_prs > 0:
            notifications.append(
                {
                    "id": "notif-inv-pr",
                    "severity": "High",
                    "title": f"{pending_prs + approved_prs} Purchase Request(s) to Process",
                    "description": f"{approved_prs} approved and {pending_prs} pending requests ready for procurement tracking.",
                }
            )
        for p in low_stock_parts[:5]:
            notifications.append(
                {
                    "id": f"part-{p.id}",
                    "severity": "Critical" if p.current_stock <= p.minimum_stock else "High",
                    "title": f"Low Stock: {p.name} ({p.part_number})",
                    "description": f"Available: {p.current_stock} {p.unit_of_measure} (Reorder point: {p.reorder_point}).",
                }
            )

    has_demo_data = any(p.is_demo_data for p in parts) or any(
        m.is_demo_data for m in machines
    )
    hist_demo_count = HistoricalDemand.query.filter_by(data_source="demonstration").count()

    return jsonify(
        {
            "role": role,
            "kpis": {
                "total_machines": total_machines,
                "critical_machines": critical_machines,
                "total_spare_parts": total_spare_parts,
                "available_inventory_units": available_inventory_units,
                "total_inventory_value": total_inventory_value,
                "low_stock_items_count": len(low_stock_parts),
                "pending_maintenance_count": pending_maintenance,
                "predicted_demand_7d": predicted_demand_7d,
                "predicted_demand_30d": predicted_demand_30d,
                "predicted_demand_90d": predicted_demand_90d,
                "pending_purchase_requests": pending_prs,
                "approved_purchase_requests": approved_prs,
                "ordered_purchase_requests": ordered_prs,
                "total_purchase_requests": len(purchase_requests),
                "total_users": total_users,
            },
            "charts": {
                "inventory_distribution": inventory_distribution,
                "demand_forecast": demand_forecast_chart,
                "maintenance_priority": maintenance_priority_chart,
            },
            "low_stock_items": [p.to_dict() for p in low_stock_parts[:8]],
            "purchase_requests": [pr.to_dict() for pr in purchase_requests[:6]],
            "notifications": notifications[:6],
            "recent_activities": recent_activities[:8],
            "data_context": {
                "contains_demonstration_data": has_demo_data or hist_demo_count > 0,
                "notice": (
                    "Includes seeded demonstration records for evaluation."
                    if has_demo_data or hist_demo_count > 0
                    else "Showing live recorded plant data."
                ),
            },
        }
    ), 200
