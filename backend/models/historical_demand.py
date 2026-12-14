"""HistoricalDemand SQLAlchemy model."""
from datetime import datetime, timezone
from database.db import db


class HistoricalDemand(db.Model):
    """Daily spare parts consumption time series used by demand forecasting models."""

    __tablename__ = "historical_demand"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    spare_part_id = db.Column(
        db.Integer, db.ForeignKey("spare_parts.id", ondelete="CASCADE"), nullable=False
    )
    demand_date = db.Column(db.Date, nullable=False)
    quantity_used = db.Column(db.Integer, nullable=False, default=0)
    machine_operating_hours = db.Column(db.Numeric(10, 2), nullable=False, default=0.0)
    maintenance_events_count = db.Column(db.Integer, nullable=False, default=0)
    data_source = db.Column(
        db.Enum("demonstration", "recorded", name="demand_data_source"),
        nullable=False,
        default="recorded",
    )
    notes = db.Column(db.String(255), nullable=True)
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    __table_args__ = (
        db.UniqueConstraint("spare_part_id", "demand_date", name="uq_hist_demand_part_date"),
    )

    spare_part = db.relationship("SparePart", back_populates="historical_demands")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "spare_part_id": self.spare_part_id,
            "demand_date": self.demand_date.isoformat() if self.demand_date else None,
            "quantity_used": self.quantity_used,
            "machine_operating_hours": float(self.machine_operating_hours or 0),
            "maintenance_events_count": self.maintenance_events_count,
            "data_source": self.data_source,
            "notes": self.notes,
        }
