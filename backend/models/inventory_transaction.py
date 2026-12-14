"""InventoryTransaction SQLAlchemy model."""
from datetime import datetime, timezone
from database.db import db


class InventoryTransaction(db.Model):
    """Audit trail for all spare part stock movements."""

    __tablename__ = "inventory_transactions"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    spare_part_id = db.Column(
        db.Integer, db.ForeignKey("spare_parts.id", ondelete="CASCADE"), nullable=False
    )
    machine_id = db.Column(
        db.Integer, db.ForeignKey("machines.id", ondelete="SET NULL"), nullable=True
    )
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    transaction_type = db.Column(
        db.Enum("IN", "OUT", "ADJUSTMENT", name="inventory_tx_type"), nullable=False
    )
    quantity = db.Column(db.Integer, nullable=False)
    previous_stock = db.Column(db.Integer, nullable=False)
    new_stock = db.Column(db.Integer, nullable=False)
    reference_number = db.Column(db.String(80), nullable=True)
    notes = db.Column(db.Text, nullable=True)
    is_demo_data = db.Column(db.Boolean, nullable=False, default=False)
    transaction_date = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    spare_part = db.relationship("SparePart", back_populates="transactions")
    machine = db.relationship("Machine")
    user = db.relationship("User")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "spare_part_id": self.spare_part_id,
            "part_number": self.spare_part.part_number if self.spare_part else None,
            "part_name": self.spare_part.name if self.spare_part else None,
            "machine_id": self.machine_id,
            "machine_code": self.machine.machine_code if self.machine else None,
            "machine_name": self.machine.name if self.machine else None,
            "user_id": self.user_id,
            "username": self.user.username if self.user else None,
            "transaction_type": self.transaction_type,
            "quantity": self.quantity,
            "previous_stock": self.previous_stock,
            "new_stock": self.new_stock,
            "reference_number": self.reference_number,
            "notes": self.notes,
            "is_demo_data": bool(self.is_demo_data),
            "transaction_date": (
                self.transaction_date.isoformat() if self.transaction_date else None
            ),
        }
