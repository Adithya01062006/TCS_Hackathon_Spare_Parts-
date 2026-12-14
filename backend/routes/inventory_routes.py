"""Spare Parts Inventory and Transactions REST routes."""
from datetime import date, datetime, timezone
from flask import Blueprint, g, jsonify, request
from sqlalchemy import desc, or_

from database.db import db
from models import HistoricalDemand, InventoryTransaction, Machine, SparePart
from services.auth_service import roles_required, token_required

inventory_bp = Blueprint("inventory", __name__, url_prefix="/api/inventory")


@inventory_bp.get("/parts")
@token_required
def list_parts():
    """Retrieve spare parts with search, category, and stock-status filtering."""
    search = (request.args.get("search") or "").strip()
    category = (request.args.get("category") or "").strip()
    status_filter = (request.args.get("status") or "").strip()

    query = SparePart.query
    if search:
        like_term = f"%{search}%"
        query = query.filter(
            or_(
                SparePart.part_number.ilike(like_term),
                SparePart.name.ilike(like_term),
                SparePart.supplier_name.ilike(like_term),
                SparePart.compatible_machine_type.ilike(like_term),
            )
        )
    if category and category.lower() != "all":
        query = query.filter(SparePart.category == category)

    parts = query.order_by(SparePart.part_number.asc()).all()
    if status_filter and status_filter.lower() != "all":
        if status_filter.lower() == "low":
            parts = [p for p in parts if p.current_stock <= p.reorder_point]
        else:
            parts = [
                p for p in parts if p.stock_status.lower() == status_filter.lower()
            ]

    categories = sorted(
        {row[0] for row in db.session.query(SparePart.category).distinct().all()}
    )
    return jsonify(
        {
            "parts": [p.to_dict() for p in parts],
            "categories": categories,
            "total": len(parts),
        }
    ), 200


@inventory_bp.get("/parts/<int:part_id>")
@token_required
def get_part(part_id: int):
    """Retrieve a single spare part with recent transactions."""
    part = SparePart.query.get_or_404(part_id)
    txs = (
        InventoryTransaction.query.filter_by(spare_part_id=part.id)
        .order_by(desc(InventoryTransaction.transaction_date))
        .limit(25)
        .all()
    )
    return jsonify(
        {"part": part.to_dict(), "transactions": [t.to_dict() for t in txs]}
    ), 200


@inventory_bp.post("/parts")
@roles_required("inventory_manager", "admin")
def create_part():
    """Add a new spare part and log initial stock transaction if > 0."""
    data = request.get_json(silent=True) or {}
    part_number = (data.get("part_number") or "").strip().upper()
    name = (data.get("name") or "").strip()
    category = (data.get("category") or "").strip()

    if not part_number or not name or not category:
        return (
            jsonify({"error": "part_number, name, and category are required."}),
            400,
        )

    if SparePart.query.filter_by(part_number=part_number).first():
        return jsonify({"error": f"Part number {part_number} already exists."}), 409

    try:
        current_stock = int(data.get("current_stock", 0))
        minimum_stock = int(data.get("minimum_stock", 10))
        reorder_point = int(data.get("reorder_point", 15))
        maximum_stock = int(data.get("maximum_stock", 100))
        unit_cost = float(data.get("unit_cost", 0))
        lead_time_days = int(data.get("lead_time_days", 7))
    except (TypeError, ValueError):
        return jsonify({"error": "Numeric fields contain invalid values."}), 400

    if current_stock < 0 or minimum_stock < 0 or unit_cost < 0 or lead_time_days < 1:
        return jsonify({"error": "Stock/cost cannot be negative and lead time >= 1."}), 400
    if maximum_stock < minimum_stock:
        return jsonify({"error": "maximum_stock must be >= minimum_stock."}), 400

    part = SparePart(
        part_number=part_number,
        name=name,
        category=category,
        description=(data.get("description") or "").strip() or None,
        unit_of_measure=(data.get("unit_of_measure") or "pcs").strip(),
        current_stock=current_stock,
        minimum_stock=minimum_stock,
        reorder_point=reorder_point,
        maximum_stock=maximum_stock,
        unit_cost=unit_cost,
        lead_time_days=lead_time_days,
        supplier_name=(data.get("supplier_name") or "").strip() or None,
        supplier_contact=(data.get("supplier_contact") or "").strip() or None,
        warehouse_location=(data.get("warehouse_location") or "").strip() or None,
        compatible_machine_type=(data.get("compatible_machine_type") or "").strip()
        or None,
        is_demo_data=False,
    )
    db.session.add(part)
    db.session.flush()

    if current_stock > 0:
        tx = InventoryTransaction(
            spare_part_id=part.id,
            user_id=g.current_user.id,
            transaction_type="IN",
            quantity=current_stock,
            previous_stock=0,
            new_stock=current_stock,
            reference_number=f"INIT-{part.part_number}",
            notes="Initial inventory creation",
        )
        db.session.add(tx)

    db.session.commit()
    return jsonify({"part": part.to_dict(), "message": "Spare part created."}), 201


@inventory_bp.put("/parts/<int:part_id>")
@roles_required("inventory_manager", "admin")
def update_part(part_id: int):
    """Update spare part metadata and thresholds."""
    part = SparePart.query.get_or_404(part_id)
    data = request.get_json(silent=True) or {}

    if "part_number" in data:
        new_num = (data["part_number"] or "").strip().upper()
        if not new_num:
            return jsonify({"error": "part_number cannot be empty."}), 400
        conflict = SparePart.query.filter(
            SparePart.part_number == new_num, SparePart.id != part.id
        ).first()
        if conflict:
            return jsonify({"error": f"Part number {new_num} already exists."}), 409
        part.part_number = new_num

    for str_field in (
        "name",
        "category",
        "description",
        "unit_of_measure",
        "supplier_name",
        "supplier_contact",
        "warehouse_location",
        "compatible_machine_type",
    ):
        if str_field in data:
            val = (data[str_field] or "").strip()
            if str_field in ("name", "category") and not val:
                return jsonify({"error": f"{str_field} cannot be empty."}), 400
            setattr(part, str_field, val or None)

    try:
        if "minimum_stock" in data:
            part.minimum_stock = max(0, int(data["minimum_stock"]))
        if "reorder_point" in data:
            part.reorder_point = max(0, int(data["reorder_point"]))
        if "maximum_stock" in data:
            part.maximum_stock = max(part.minimum_stock, int(data["maximum_stock"]))
        if "unit_cost" in data:
            part.unit_cost = max(0.0, float(data["unit_cost"]))
        if "lead_time_days" in data:
            part.lead_time_days = max(1, int(data["lead_time_days"]))
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid numeric value in update payload."}), 400

    db.session.commit()
    return jsonify({"part": part.to_dict(), "message": "Spare part updated."}), 200


@inventory_bp.delete("/parts/<int:part_id>")
@roles_required("inventory_manager", "admin")
def delete_part(part_id: int):
    """Delete a spare part."""
    part = SparePart.query.get_or_404(part_id)
    db.session.delete(part)
    db.session.commit()
    return jsonify({"message": f"Spare part {part.part_number} deleted."}), 200


@inventory_bp.post("/parts/<int:part_id>/stock")
@roles_required("inventory_manager", "admin")
def adjust_stock(part_id: int):
    """Adjust stock quantity (IN, OUT, ADJUSTMENT) and record transaction + demand."""
    part = SparePart.query.get_or_404(part_id)
    data = request.get_json(silent=True) or {}

    tx_type = (data.get("transaction_type") or "").strip().upper()
    if tx_type not in ("IN", "OUT", "ADJUSTMENT"):
        return (
            jsonify({"error": "transaction_type must be IN, OUT, or ADJUSTMENT."}),
            400,
        )

    try:
        quantity = int(data.get("quantity", 0))
    except (TypeError, ValueError):
        return jsonify({"error": "quantity must be an integer."}), 400

    if quantity <= 0:
        return jsonify({"error": "quantity must be greater than 0."}), 400

    machine_id = data.get("machine_id")
    if machine_id:
        if not Machine.query.get(machine_id):
            return jsonify({"error": "Referenced machine_id does not exist."}), 404

    previous_stock = part.current_stock
    if tx_type == "IN":
        new_stock = previous_stock + quantity
    elif tx_type == "OUT":
        if quantity > previous_stock:
            return (
                jsonify(
                    {
                        "error": f"Insufficient stock. Available: {previous_stock}, requested: {quantity}."
                    }
                ),
                400,
            )
        new_stock = previous_stock - quantity
    else:
        # ADJUSTMENT sets exact target stock level when quantity represents new count
        new_stock = quantity
        quantity = max(1, abs(new_stock - previous_stock))

    part.current_stock = new_stock
    tx = InventoryTransaction(
        spare_part_id=part.id,
        machine_id=machine_id or None,
        user_id=g.current_user.id,
        transaction_type=tx_type,
        quantity=quantity,
        previous_stock=previous_stock,
        new_stock=new_stock,
        reference_number=(data.get("reference_number") or "").strip() or None,
        notes=(data.get("notes") or "").strip() or None,
        is_demo_data=False,
        transaction_date=datetime.now(timezone.utc),
    )
    db.session.add(tx)

    # Record outbound consumption into historical_demand for ML retraining
    if tx_type == "OUT":
        today = date.today()
        existing_hist = HistoricalDemand.query.filter_by(
            spare_part_id=part.id, demand_date=today
        ).first()
        if existing_hist:
            existing_hist.quantity_used += quantity
            existing_hist.data_source = "recorded"
        else:
            db.session.add(
                HistoricalDemand(
                    spare_part_id=part.id,
                    demand_date=today,
                    quantity_used=quantity,
                    data_source="recorded",
                    notes="Logged from inventory issue transaction",
                )
            )

    db.session.commit()
    return jsonify(
        {
            "part": part.to_dict(),
            "transaction": tx.to_dict(),
            "message": "Stock updated successfully.",
        }
    ), 200


@inventory_bp.get("/transactions")
@token_required
def list_transactions():
    """Retrieve recent inventory transactions with optional filters."""
    part_id = request.args.get("spare_part_id", type=int)
    tx_type = (request.args.get("transaction_type") or "").strip().upper()
    limit = min(request.args.get("limit", default=100, type=int), 500)

    query = InventoryTransaction.query
    if part_id:
        query = query.filter_by(spare_part_id=part_id)
    if tx_type in ("IN", "OUT", "ADJUSTMENT"):
        query = query.filter_by(transaction_type=tx_type)

    txs = query.order_by(desc(InventoryTransaction.transaction_date)).limit(limit).all()
    return jsonify({"transactions": [t.to_dict() for t in txs]}), 200
