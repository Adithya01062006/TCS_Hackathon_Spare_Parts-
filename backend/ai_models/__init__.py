"""AI/ML package for demand forecasting, maintenance prioritization, and recommendations."""
from .demand_forecaster import forecast_all_parts, forecast_spare_part
from .maintenance_prioritizer import (
    evaluate_machine_priority,
    recalculate_all_machine_priorities,
)
from .recommendation_engine import generate_recommendations

__all__ = [
    "forecast_spare_part",
    "forecast_all_parts",
    "evaluate_machine_priority",
    "recalculate_all_machine_priorities",
    "generate_recommendations",
]
