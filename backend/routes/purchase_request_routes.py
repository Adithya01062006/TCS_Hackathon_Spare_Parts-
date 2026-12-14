"""Spare Parts Purchase Request Workflow REST routes."""
from datetime import datetime, timezone
from flask import Blueprint, g, jsonify, request
from sqlalchemy import desc

from database.db import db
from models import InventoryTransaction, Machine, PurchaseRequest, SparePart
from services.auth_service import roles_required, token_required

purchase_request_bp = Blueprint(
    "purchase_requests", __name__, url_prefix="/api/purchase-requests"
)

VALID_URGENCIES = {"Critical", "High", "Medium", "Low"}


@purchase_request_bp.get("")
@token_required
def list_purchase_requests():
    """List purchase requests (Engineers see their own; Admin & Inventory Manager see all)."""
    status_filter = (request.args.get("status") or "").strip()
    query = PurchaseRequest.query

    if g.current_user.role == "engineer":
        query = query.filter_by(requested_by_user_id=g.current_user.id)

    if status_filter and status_filter.lower() != "all":
        query = query.filter_by(status=status_filter)

    items = query.order_by(desc(PurchaseRequest.created_at)).all()
    return jsonify({"purchase_requests": [p.to_dict() for p in items]}), 200


@purchase_request_bp.post("")
@roles_required("engineer", "admin")
def create_purchase_request():
    """Submit a spare parts purchase request (Engineer or Admin)."""
    data = request.get_json(silent=True) or {}
    spare_part_id = data.get("spare_part_id")
    machine_id = data.get("machine_id") or None
    reason = (data.get("reason") or "").strip()
    urgency = (data.get("urgency") or "Medium").strip()

    part = SparePart.query.get(spare_part_id)
    if not part:
        return jsonify({"error": "Valid spare_part_id is required."}), 400
    if machine_id and not Machine.query.get(machine_id):
        return jsonify({"error": "Referenced machine_id does not exist."}), 404
    if urgency not in VALID_URGENCIES:
        return jsonify({"error": "Invalid urgency level."}), 400
    if not reason:
        return jsonify({"error": "Reason for purchase request is required."}), 400

    try:
        qty = int(data.get("requested_quantity", 0))
    except (TypeError, ValueError):
        return jsonify({"error": "requested_quantity must be an integer."}), 400
    if qty <= 0:
        return jsonify({"error": "requested_quantity must be greater than 0."}), 400

    last_pr = PurchaseRequest.query.order_by(desc(PurchaseRequest.id)).first()
    next_seq = (last_pr.id + 1001) if last_pr else 1001
    req_number = f"PR-{next_seq}"

    pr = PurchaseRequest(
        request_number=req_number,
        spare_part_id=part.id,
        machine_id=machine_id,
        requested_by_user_id=g.current_user.id,
        requested_quantity=qty,
        estimated_cost=round(qty * float(part.unit_cost or 0), 2),
        urgency=urgency,
        status="Pending",
        reason=reason,
    )
    db.session.add(pr)
    db.session.commit()
    return jsonify({"purchase_request": pr.to_dict(), "message": f"Created {req_number}."}), 201


@purchase_request_bp.patch("/<int:pr_id>/approve")
@roles_required("admin")
def approve_purchase_request(pr_id: int):
    """Approve a pending purchase request (Admin only)."""
    pr = PurchaseRequest.query.get_or_404(pr_id)
    if pr.status not in ("Pending",):
        return jsonify({"error": f"Cannot approve request in '{pr.status}' status."}), 400

    data = request.get_json(silent=True) or {}
    pr.status = "Approved"
    pr.approved_by_user_id = g.current_user.id
    pr.admin_notes = (data.get("admin_notes") or "").strip() or pr.admin_notes
    db.session.commit()
    return jsonify({"purchase_request": pr.to_dict(), "message": "Purchase request approved."}), 200


@purchase_request_bp.patch("/<int:pr_id>/reject")
@roles_required("admin", "inventory_manager")
def reject_purchase_request(pr_id: int):
    """Reject a purchase request with notes (Admin or Inventory Manager)."""
    pr = PurchaseRequest.query.get_or_404(pr_id)
    if pr.status in ("Fulfilled", "Rejected"):
        return jsonify({"error": f"Request is already '{pr.status}'."}), 400

    data = request.get_json(silent=True) or {}
    note = (data.get("notes") or data.get("admin_notes") or "").strip()
    pr.status = "Rejected"
    if g.current_user.role == "admin":
        pr.approved_by_user_id = g.current_user.id
        if note:
            pr.admin_notes = note
    else:
        pr.processed_by_user_id = g.current_user.id
        if note:
            pr.inventory_notes = note
    db.session.commit()
    return jsonify({"purchase_request": pr.to_dict(), "message": "Purchase request rejected."}), 200


@purchase_request_bp.patch("/<int:pr_id>/process")
@roles_required("inventory_manager", "admin")
def process_purchase_request(pr_id: int):
    """
    Process a purchase request (Inventory Manager or Admin):
    - action='Ordered': marks the order as placed with supplier
    - action='Fulfilled': marks received, increments spare_parts.current_stock, and logs IN transaction
    """
    pr = PurchaseRequest.query.get_or_404(pr_id)
    if pr.status in ("Fulfilled", "Rejected"):
        return jsonify({"error": f"Cannot process request in '{pr.status}' status."}), 400

    data = request.get_json(silent=True) or {}
    action = (data.get("action") or "").strip()
    note = (data.get("inventory_notes") or "").strip()

    if action not in ("Ordered", "Fulfilled"):
        return jsonify({"error": "action must be 'Ordered' or 'Fulfilled'."}), 400

    pr.processed_by_user_id = g.current_user.id
    if note:
        pr.inventory_notes = note

    if action == "Ordered":
        pr.status = "Ordered"
        db.session.commit()
        return jsonify({"purchase_request": pr.to_dict(), "message": "Marked as Ordered."}), 200

    # Fulfilled: increment spare part stock & record IN transaction
    try:
        received_qty = int(data.get("received_quantity") or pr.requested_quantity)
    except (TypeError, ValueError):
        return jsonify({"error": "received_quantity must be an integer."}), 400
    if received_qty <= 0:
        return jsonify({"error": "received_quantity must be greater than 0."}), 400

    part = pr.spare_part
    previous_stock = part.current_stock
    part.current_stock = previous_stock + received_qty
    pr.status = "Fulfilled"

    tx = InventoryTransaction(
        spare_part_id=part.id,
        machine_id=pr.machine_id,
        user_id=g.current_user.id,
        transaction_type="IN",
        quantity=received_qty,
        previous_stock=previous_stock,
        new_stock=part.current_stock,
        reference_number=pr.request_number,
        notes=note or f"Stock received from purchase request {pr.request_number}",
        is_demo_data=False,
        transaction_date=datetime.now(timezone.utc),
    )
    db.session.add(tx)
    db.session.commit()
    return jsonify(
        {
            "purchase_request": pr.to_dict(),
            "part": part.to_dict(),
            "message": f"Fulfilled {pr.request_number} and added +{received_qty} to stock.",
        }
    ), 200
