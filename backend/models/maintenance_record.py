"""MaintenanceRecord SQLAlchemy model."""
from datetime import datetime, timezone
from database.db import db


class MaintenanceRecord(db.Model):
    """Scheduled, ongoing, and historical maintenance work orders."""

    __tablename__ = "maintenance_records"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    machine_id = db.Column(
        db.Integer, db.ForeignKey("machines.id", ondelete="CASCADE"), nullable=False
    )
    spare_part_id = db.Column(
        db.Integer, db.ForeignKey("spare_parts.id", ondelete="SET NULL"), nullable=True
    )
    part_quantity_used = db.Column(db.Integer, nullable=False, default=0)
    performed_by_user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    maintenance_type = db.Column(
        db.Enum(
            "Preventive",
            "Corrective",
            "Emergency",
            "Inspection",
            name="maintenance_type_enum",
        ),
        nullable=False,
    )
    status = db.Column(
        db.Enum(
            "Scheduled",
            "In Progress",
            "Completed",
            "Overdue",
            "Cancelled",
            name="maintenance_status_enum",
        ),
        nullable=False,
        default="Scheduled",
    )
    scheduled_date = db.Column(db.Date, nullable=False)
    completed_date = db.Column(db.Date, nullable=True)
    operating_hours_at_service = db.Column(db.Numeric(12, 2), nullable=True)
    downtime_hours = db.Column(db.Numeric(6, 2), nullable=False, default=0.0)
    cost = db.Column(db.Numeric(10, 2), nullable=False, default=0.0)
    is_breakdown = db.Column(db.Boolean, nullable=False, default=False)
    description = db.Column(db.Text, nullable=False)
    technician_notes = db.Column(db.Text, nullable=True)
    is_demo_data = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    machine = db.relationship("Machine", back_populates="maintenance_records")
    spare_part = db.relationship("SparePart")
    performed_by = db.relationship("User")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "machine_id": self.machine_id,
            "machine_code": self.machine.machine_code if self.machine else None,
            "machine_name": self.machine.name if self.machine else None,
            "spare_part_id": self.spare_part_id,
            "part_number": self.spare_part.part_number if self.spare_part else None,
            "part_name": self.spare_part.name if self.spare_part else None,
            "part_quantity_used": self.part_quantity_used,
            "performed_by_user_id": self.performed_by_user_id,
            "performed_by_name": self.performed_by.full_name if self.performed_by else None,
            "maintenance_type": self.maintenance_type,
            "status": self.status,
            "scheduled_date": (
                self.scheduled_date.isoformat() if self.scheduled_date else None
            ),
            "completed_date": (
                self.completed_date.isoformat() if self.completed_date else None
            ),
            "operating_hours_at_service": (
                float(self.operating_hours_at_service)
                if self.operating_hours_at_service is not None
                else None
            ),
            "downtime_hours": float(self.downtime_hours or 0),
            "cost": float(self.cost or 0),
            "is_breakdown": bool(self.is_breakdown),
            "description": self.description,
            "technician_notes": self.technician_notes,
            "is_demo_data": bool(self.is_demo_data),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
