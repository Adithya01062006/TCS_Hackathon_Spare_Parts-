"""DemandPrediction SQLAlchemy model."""
from datetime import datetime, timezone
from database.db import db


class DemandPrediction(db.Model):
    """Persisted ML demand forecasts (7, 30, 90 days) and evaluation metrics."""

    __tablename__ = "demand_predictions"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    spare_part_id = db.Column(
        db.Integer, db.ForeignKey("spare_parts.id", ondelete="CASCADE"), nullable=False
    )
    prediction_date = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    horizon_days = db.Column(db.Integer, nullable=False)
    predicted_demand = db.Column(db.Numeric(10, 2), nullable=False)
    suggested_reorder_qty = db.Column(db.Integer, nullable=False, default=0)
    confidence_score = db.Column(db.Numeric(5, 2), nullable=True)
    model_name = db.Column(db.String(80), nullable=False)
    mae_score = db.Column(db.Numeric(10, 4), nullable=True)
    rmse_score = db.Column(db.Numeric(10, 4), nullable=True)
    r2_score = db.Column(db.Numeric(10, 4), nullable=True)
    forecast_basis = db.Column(
        db.Enum(
            "demonstration_data",
            "validated_production_data",
            name="forecast_basis_enum",
        ),
        nullable=False,
        default="demonstration_data",
    )
    training_samples = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    spare_part = db.relationship("SparePart", back_populates="predictions")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "spare_part_id": self.spare_part_id,
            "part_number": self.spare_part.part_number if self.spare_part else None,
            "part_name": self.spare_part.name if self.spare_part else None,
            "category": self.spare_part.category if self.spare_part else None,
            "current_stock": self.spare_part.current_stock if self.spare_part else None,
            "reorder_point": self.spare_part.reorder_point if self.spare_part else None,
            "unit_cost": float(self.spare_part.unit_cost or 0) if self.spare_part else 0,
            "prediction_date": (
                self.prediction_date.isoformat() if self.prediction_date else None
            ),
            "horizon_days": self.horizon_days,
            "predicted_demand": float(self.predicted_demand or 0),
            "suggested_reorder_qty": self.suggested_reorder_qty,
            "confidence_score": (
                float(self.confidence_score) if self.confidence_score is not None else None
            ),
            "model_name": self.model_name,
            "mae_score": float(self.mae_score) if self.mae_score is not None else None,
            "rmse_score": float(self.rmse_score) if self.rmse_score is not None else None,
            "r2_score": float(self.r2_score) if self.r2_score is not None else None,
            "forecast_basis": self.forecast_basis,
            "training_samples": self.training_samples,
        }
