"""PurchaseRequest SQLAlchemy model."""
from datetime import datetime, timezone
from database.db import db


class PurchaseRequest(db.Model):
    """Spare parts purchase request submitted by Engineers and processed by Admin/Inventory."""

    __tablename__ = "purchase_requests"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    request_number = db.Column(db.String(40), nullable=False, unique=True)
    spare_part_id = db.Column(
        db.Integer, db.ForeignKey("spare_parts.id", ondelete="CASCADE"), nullable=False
    )
    machine_id = db.Column(
        db.Integer, db.ForeignKey("machines.id", ondelete="SET NULL"), nullable=True
    )
    requested_by_user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    approved_by_user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    processed_by_user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    requested_quantity = db.Column(db.Integer, nullable=False)
    estimated_cost = db.Column(db.Numeric(12, 2), nullable=False, default=0.0)
    urgency = db.Column(
        db.Enum("Critical", "High", "Medium", "Low", name="pr_urgency_enum"),
        nullable=False,
        default="Medium",
    )
    status = db.Column(
        db.Enum(
            "Pending",
            "Approved",
            "Ordered",
            "Fulfilled",
            "Rejected",
            name="pr_status_enum",
        ),
        nullable=False,
        default="Pending",
    )
    reason = db.Column(db.Text, nullable=False)
    admin_notes = db.Column(db.Text, nullable=True)
    inventory_notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    spare_part = db.relationship("SparePart")
    machine = db.relationship("Machine")
    requested_by = db.relationship("User", foreign_keys=[requested_by_user_id])
    approved_by = db.relationship("User", foreign_keys=[approved_by_user_id])
    processed_by = db.relationship("User", foreign_keys=[processed_by_user_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "request_number": self.request_number,
            "spare_part_id": self.spare_part_id,
            "part_number": self.spare_part.part_number if self.spare_part else None,
            "part_name": self.spare_part.name if self.spare_part else None,
            "current_stock": self.spare_part.current_stock if self.spare_part else None,
            "unit_of_measure": (
                self.spare_part.unit_of_measure if self.spare_part else "pcs"
            ),
            "machine_id": self.machine_id,
            "machine_code": self.machine.machine_code if self.machine else None,
            "machine_name": self.machine.name if self.machine else None,
            "requested_by_user_id": self.requested_by_user_id,
            "requested_by_name": (
                self.requested_by.full_name if self.requested_by else None
            ),
            "approved_by_name": (
                self.approved_by.full_name if self.approved_by else None
            ),
            "processed_by_name": (
                self.processed_by.full_name if self.processed_by else None
            ),
            "requested_quantity": self.requested_quantity,
            "estimated_cost": float(self.estimated_cost or 0),
            "urgency": self.urgency,
            "status": self.status,
            "reason": self.reason,
            "admin_notes": self.admin_notes,
            "inventory_notes": self.inventory_notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
