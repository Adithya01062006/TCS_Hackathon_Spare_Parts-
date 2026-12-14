"""Machine SQLAlchemy model."""
from datetime import datetime, timezone
from database.db import db


class Machine(db.Model):
    """Industrial machine asset with operating hours, condition, and priority."""

    __tablename__ = "machines"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    machine_code = db.Column(db.String(50), nullable=False, unique=True)
    name = db.Column(db.String(120), nullable=False)
    machine_type = db.Column(db.String(80), nullable=False)
    department = db.Column(db.String(80), nullable=False)
    location = db.Column(db.String(120), nullable=False)
    manufacturer = db.Column(db.String(100), nullable=True)
    model_number = db.Column(db.String(80), nullable=True)
    installation_date = db.Column(db.Date, nullable=True)
    operating_hours = db.Column(db.Numeric(12, 2), nullable=False, default=0.0)
    rated_service_interval_hours = db.Column(
        db.Numeric(10, 2), nullable=False, default=2000.0
    )
    hours_since_last_maintenance = db.Column(
        db.Numeric(10, 2), nullable=False, default=0.0
    )
    last_maintenance_date = db.Column(db.Date, nullable=True)
    next_scheduled_maintenance = db.Column(db.Date, nullable=True)
    condition_status = db.Column(
        db.Enum(
            "Optimal", "Good", "Fair", "Poor", "Critical", name="machine_condition"
        ),
        nullable=False,
        default="Good",
    )
    operational_status = db.Column(
        db.Enum(
            "Running",
            "Idle",
            "Under Maintenance",
            "Down",
            name="machine_operational_status",
        ),
        nullable=False,
        default="Running",
    )
    criticality_level = db.Column(
        db.Enum("Low", "Medium", "High", "Critical", name="machine_criticality"),
        nullable=False,
        default="Medium",
    )
    calculated_priority = db.Column(
        db.Enum("Low", "Medium", "High", "Critical", name="machine_priority"),
        nullable=False,
        default="Low",
    )
    priority_score = db.Column(db.Numeric(5, 2), nullable=False, default=0.0)
    priority_explanation = db.Column(db.Text, nullable=True)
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

    maintenance_records = db.relationship(
        "MaintenanceRecord",
        back_populates="machine",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "machine_code": self.machine_code,
            "name": self.name,
            "machine_type": self.machine_type,
            "department": self.department,
            "location": self.location,
            "manufacturer": self.manufacturer,
            "model_number": self.model_number,
            "installation_date": (
                self.installation_date.isoformat() if self.installation_date else None
            ),
            "operating_hours": float(self.operating_hours or 0),
            "rated_service_interval_hours": float(
                self.rated_service_interval_hours or 2000
            ),
            "hours_since_last_maintenance": float(
                self.hours_since_last_maintenance or 0
            ),
            "last_maintenance_date": (
                self.last_maintenance_date.isoformat()
                if self.last_maintenance_date
                else None
            ),
            "next_scheduled_maintenance": (
                self.next_scheduled_maintenance.isoformat()
                if self.next_scheduled_maintenance
                else None
            ),
            "condition_status": self.condition_status,
            "operational_status": self.operational_status,
            "criticality_level": self.criticality_level,
            "calculated_priority": self.calculated_priority,
            "priority_score": float(self.priority_score or 0),
            "priority_explanation": self.priority_explanation,
            "is_demo_data": bool(self.is_demo_data),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
