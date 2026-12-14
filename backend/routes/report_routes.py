"""Reports and CSV Export REST routes."""
import csv
import io
from flask import Blueprint, Response, jsonify

from models import DemandPrediction, Machine, MaintenanceRecord, SparePart
from services.auth_service import token_required

report_bp = Blueprint("reports", __name__, url_prefix="/api/reports")


@report_bp.get("/inventory")
@token_required
def inventory_report():
    """Structured inventory valuation and stock status report."""
    parts = SparePart.query.order_by(SparePart.category.asc(), SparePart.part_number.asc()).all()
    items = [p.to_dict() for p in parts]
    total_value = round(sum(item["inventory_value"] for item in items), 2)
    low_stock_count = sum(1 for p in parts if p.current_stock <= p.reorder_point)
    overstocked_count = sum(1 for p in parts if p.current_stock > p.maximum_stock)

    return jsonify(
        {
            "summary": {
                "total_parts": len(items),
                "total_units": sum(item["current_stock"] for item in items),
                "total_inventory_value": total_value,
                "low_stock_count": low_stock_count,
                "overstocked_count": overstocked_count,
            },
            "items": items,
        }
    ), 200


@report_bp.get("/demand")
@token_required
def demand_report():
    """Structured 7/30/90-day demand prediction and model performance report."""
    preds = DemandPrediction.query.order_by(
        DemandPrediction.horizon_days.asc(), DemandPrediction.predicted_demand.desc()
    ).all()
    items = [p.to_dict() for p in preds]
    preds_30 = [p for p in items if p["horizon_days"] == 30]
    total_reorder_cost = round(
        sum(p["suggested_reorder_qty"] * p["unit_cost"] for p in preds_30), 2
    )

    return jsonify(
        {
            "summary": {
                "total_prediction_rows": len(items),
                "total_30d_predicted_units": round(
                    sum(p["predicted_demand"] for p in preds_30), 2
                ),
                "estimated_30d_reorder_budget": total_reorder_cost,
            },
            "items": items,
        }
    ), 200


@report_bp.get("/maintenance")
@token_required
def maintenance_report():
    """Structured machine priority and maintenance history report."""
    machines = Machine.query.order_by(Machine.priority_score.desc()).all()
    records = MaintenanceRecord.query.order_by(MaintenanceRecord.scheduled_date.desc()).all()
    total_cost = round(sum(float(r.cost or 0) for r in records), 2)
    total_downtime = round(sum(float(r.downtime_hours or 0) for r in records), 2)

    return jsonify(
        {
            "summary": {
                "total_machines": len(machines),
                "critical_machines": sum(
                    1 for m in machines if m.calculated_priority == "Critical"
                ),
                "total_maintenance_records": len(records),
                "total_maintenance_cost": total_cost,
                "total_downtime_hours": total_downtime,
            },
            "machines": [m.to_dict() for m in machines],
            "records": [r.to_dict() for r in records],
        }
    ), 200


@report_bp.get("/export/<string:report_type>")
@token_required
def export_csv(report_type: str):
    """Export inventory, demand, or maintenance reports as downloadable CSV."""
    output = io.StringIO()
    writer = csv.writer(output)

    if report_type == "inventory":
        writer.writerow(
            [
                "Part Number",
                "Name",
                "Category",
                "Current Stock",
                "Minimum Stock",
                "Reorder Point",
                "Maximum Stock",
                "Unit Cost",
                "Inventory Value",
                "Stock Status",
                "Lead Time (Days)",
                "Supplier",
                "Demo Data",
            ]
        )
        for p in SparePart.query.order_by(SparePart.part_number.asc()).all():
            d = p.to_dict()
            writer.writerow(
                [
                    d["part_number"],
                    d["name"],
                    d["category"],
                    d["current_stock"],
                    d["minimum_stock"],
                    d["reorder_point"],
                    d["maximum_stock"],
                    d["unit_cost"],
                    d["inventory_value"],
                    d["stock_status"],
                    d["lead_time_days"],
                    d["supplier_name"] or "",
                    "Yes" if d["is_demo_data"] else "No",
                ]
            )
        filename = "inventory_report.csv"

    elif report_type == "demand":
        writer.writerow(
            [
                "Part Number",
                "Part Name",
                "Horizon (Days)",
                "Predicted Demand",
                "Current Stock",
                "Suggested Reorder Qty",
                "Model",
                "MAE",
                "RMSE",
                "R2",
                "Confidence %",
                "Forecast Basis",
            ]
        )
        for p in DemandPrediction.query.order_by(
            DemandPrediction.horizon_days.asc(), DemandPrediction.predicted_demand.desc()
        ).all():
            d = p.to_dict()
            writer.writerow(
                [
                    d["part_number"],
                    d["part_name"],
                    d["horizon_days"],
                    d["predicted_demand"],
                    d["current_stock"],
                    d["suggested_reorder_qty"],
                    d["model_name"],
                    d["mae_score"],
                    d["rmse_score"],
                    d["r2_score"],
                    d["confidence_score"],
                    d["forecast_basis"],
                ]
            )
        filename = "demand_prediction_report.csv"

    elif report_type == "maintenance":
        writer.writerow(
            [
                "Machine Code",
                "Machine Name",
                "Department",
                "Operating Hours",
                "Hours Since Maintenance",
                "Condition",
                "Operational Status",
                "Calculated Priority",
                "Priority Score",
                "Explanation",
            ]
        )
        for m in Machine.query.order_by(Machine.priority_score.desc()).all():
            d = m.to_dict()
            writer.writerow(
                [
                    d["machine_code"],
                    d["name"],
                    d["department"],
                    d["operating_hours"],
                    d["hours_since_last_maintenance"],
                    d["condition_status"],
                    d["operational_status"],
                    d["calculated_priority"],
                    d["priority_score"],
                    d["priority_explanation"] or "",
                ]
            )
        filename = "maintenance_priority_report.csv"
    else:
        return jsonify({"error": "Invalid report_type. Use inventory, demand, or maintenance."}), 400

    csv_bytes = output.getvalue()
    return Response(
        csv_bytes,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
