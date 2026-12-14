"""SparePart SQLAlchemy model."""
from datetime import datetime, timezone
from database.db import db


class SparePart(db.Model):
    """Spare part inventory item with stock thresholds and supplier metadata."""

    __tablename__ = "spare_parts"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    part_number = db.Column(db.String(50), nullable=False, unique=True)
    name = db.Column(db.String(120), nullable=False)
    category = db.Column(db.String(80), nullable=False)
    description = db.Column(db.Text, nullable=True)
    unit_of_measure = db.Column(db.String(30), nullable=False, default="pcs")
    current_stock = db.Column(db.Integer, nullable=False, default=0)
    minimum_stock = db.Column(db.Integer, nullable=False, default=10)
    reorder_point = db.Column(db.Integer, nullable=False, default=15)
    maximum_stock = db.Column(db.Integer, nullable=False, default=100)
    unit_cost = db.Column(db.Numeric(10, 2), nullable=False, default=0.0)
    lead_time_days = db.Column(db.Integer, nullable=False, default=7)
    supplier_name = db.Column(db.String(120), nullable=True)
    supplier_contact = db.Column(db.String(120), nullable=True)
    warehouse_location = db.Column(db.String(80), nullable=True)
    compatible_machine_type = db.Column(db.String(80), nullable=True)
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

    transactions = db.relationship(
        "InventoryTransaction",
        back_populates="spare_part",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    historical_demands = db.relationship(
        "HistoricalDemand",
        back_populates="spare_part",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    predictions = db.relationship(
        "DemandPrediction",
        back_populates="spare_part",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )

    @property
    def stock_status(self) -> str:
        if self.current_stock <= 0:
            return "Out of Stock"
        if self.current_stock <= self.minimum_stock:
            return "Critical Low"
        if self.current_stock <= self.reorder_point:
            return "Low Stock"
        if self.current_stock > self.maximum_stock:
            return "Overstocked"
        return "Adequate"

    def to_dict(self) -> dict:
        unit_cost = float(self.unit_cost or 0)
        return {
            "id": self.id,
            "part_number": self.part_number,
            "name": self.name,
            "category": self.category,
            "description": self.description,
            "unit_of_measure": self.unit_of_measure,
            "current_stock": self.current_stock,
            "minimum_stock": self.minimum_stock,
            "reorder_point": self.reorder_point,
            "maximum_stock": self.maximum_stock,
            "unit_cost": unit_cost,
            "inventory_value": round(self.current_stock * unit_cost, 2),
            "lead_time_days": self.lead_time_days,
            "supplier_name": self.supplier_name,
            "supplier_contact": self.supplier_contact,
            "warehouse_location": self.warehouse_location,
            "compatible_machine_type": self.compatible_machine_type,
            "stock_status": self.stock_status,
            "is_demo_data": bool(self.is_demo_data),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
