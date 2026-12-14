"""Models package exposing all SQLAlchemy entities."""
from .user import User
from .machine import Machine
from .spare_part import SparePart
from .inventory_transaction import InventoryTransaction
from .historical_demand import HistoricalDemand
from .maintenance_record import MaintenanceRecord
from .demand_prediction import DemandPrediction
from .recommendation import Recommendation
from .purchase_request import PurchaseRequest

__all__ = [
    "User",
    "Machine",
    "SparePart",
    "InventoryTransaction",
    "HistoricalDemand",
    "MaintenanceRecord",
    "DemandPrediction",
    "Recommendation",
    "PurchaseRequest",
]
