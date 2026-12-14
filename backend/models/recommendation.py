"""Recommendation SQLAlchemy model."""
from datetime import datetime, timezone
from database.db import db


class Recommendation(db.Model):
    """AI-generated inventory and maintenance action recommendations."""

    __tablename__ = "recommendations"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    recommendation_type = db.Column(
        db.Enum(
            "REORDER_PART",
            "MONITOR_STOCK",
            "SCHEDULE_MAINTENANCE",
            "IMMEDIATE_ATTENTION",
            "AVOID_OVERSTOCK",
            name="recommendation_type_enum",
        ),
        nullable=False,
    )
    severity = db.Column(
        db.Enum("Critical", "High", "Medium", "Low", name="recommendation_severity"),
        nullable=False,
        default="Medium",
    )
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    rationale = db.Column(db.Text, nullable=False)
    spare_part_id = db.Column(
        db.Integer, db.ForeignKey("spare_parts.id", ondelete="CASCADE"), nullable=True
    )
    machine_id = db.Column(
        db.Integer, db.ForeignKey("machines.id", ondelete="CASCADE"), nullable=True
    )
    suggested_action = db.Column(db.String(255), nullable=True)
    estimated_cost_impact = db.Column(db.Numeric(12, 2), nullable=False, default=0.0)
    status = db.Column(
        db.Enum(
            "Active",
            "Acknowledged",
            "Resolved",
            "Dismissed",
            name="recommendation_status",
        ),
        nullable=False,
        default="Active",
    )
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

    spare_part = db.relationship("SparePart")
    machine = db.relationship("Machine")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "recommendation_type": self.recommendation_type,
            "severity": self.severity,
            "title": self.title,
            "description": self.description,
            "rationale": self.rationale,
            "spare_part_id": self.spare_part_id,
            "part_number": self.spare_part.part_number if self.spare_part else None,
            "part_name": self.spare_part.name if self.spare_part else None,
            "machine_id": self.machine_id,
            "machine_code": self.machine.machine_code if self.machine else None,
            "machine_name": self.machine.name if self.machine else None,
            "suggested_action": self.suggested_action,
            "estimated_cost_impact": float(self.estimated_cost_impact or 0),
            "status": self.status,
            "is_demo_data": bool(self.is_demo_data),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
