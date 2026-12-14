"""Scikit-learn Spare Parts Demand Forecasting Engine."""
from __future__ import annotations

import math
from datetime import date, datetime, timedelta, timezone
from typing import Any

import numpy as np
import pandas as pd

try:
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.linear_model import Ridge
    from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler

    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False

from database.db import db
from models import DemandPrediction, HistoricalDemand, SparePart


HORIZONS = (7, 30, 90)
MIN_ML_SAMPLES = 21


class _NumpyRidgeEstimator:
    """Pure-NumPy Ridge Regression fallback when compiled sklearn DLLs are blocked."""

    def __init__(self, alpha: float = 2.0):
        self.alpha = alpha
        self.mean_: np.ndarray | None = None
        self.scale_: np.ndarray | None = None
        self.coef_: np.ndarray | None = None
        self.intercept_: float = 0.0

    def fit(self, X: np.ndarray, y: np.ndarray) -> "_NumpyRidgeEstimator":
        self.mean_ = np.mean(X, axis=0)
        self.scale_ = np.where(np.std(X, axis=0) > 1e-8, np.std(X, axis=0), 1.0)
        Xs = (X - self.mean_) / self.scale_
        self.intercept_ = float(np.mean(y))
        yc = y - self.intercept_
        n_features = Xs.shape[1]
        gram = Xs.T @ Xs + self.alpha * np.eye(n_features)
        self.coef_ = np.linalg.solve(gram, Xs.T @ yc)
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        Xs = (X - self.mean_) / self.scale_
        return Xs @ self.coef_ + self.intercept_


def _compute_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    """Compute MAE, RMSE, and R2 using scikit-learn when available or exact NumPy math."""
    if SKLEARN_AVAILABLE:
        mae = float(mean_absolute_error(y_true, y_pred))
        rmse = float(math.sqrt(mean_squared_error(y_true, y_pred)))
        r2 = float(r2_score(y_true, y_pred)) if np.var(y_true) > 1e-9 else 0.0
    else:
        err = y_true - y_pred
        mae = float(np.mean(np.abs(err)))
        rmse = float(math.sqrt(np.mean(err ** 2)))
        ss_tot = float(np.sum((y_true - np.mean(y_true)) ** 2))
        ss_res = float(np.sum(err ** 2))
        r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 1e-9 else 0.0

    return {
        "mae": round(mae, 4),
        "rmse": round(rmse, 4),
        "r2": round(max(min(r2, 1.0), -1.0), 4),
    }


def _build_feature_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Create lag, rolling, calendar, and operational features for daily demand."""
    work = df.sort_values("demand_date").copy()
    work["demand_date"] = pd.to_datetime(work["demand_date"])
    work["t"] = np.arange(len(work), dtype=float)

    dow = work["demand_date"].dt.day_of_week.astype(float)
    doy = work["demand_date"].dt.day_of_year.astype(float)
    work["sin_dow"] = np.sin(2 * np.pi * dow / 7.0)
    work["cos_dow"] = np.cos(2 * np.pi * dow / 7.0)
    work["sin_doy"] = np.sin(2 * np.pi * doy / 365.25)
    work["cos_doy"] = np.cos(2 * np.pi * doy / 365.25)

    y = work["quantity_used"].astype(float)
    work["lag_1"] = y.shift(1).bfill()
    work["lag_7"] = y.shift(7).bfill()
    work["lag_14"] = y.shift(14).bfill()
    work["rolling_mean_7"] = y.shift(1).rolling(7, min_periods=1).mean().bfill()
    work["rolling_mean_14"] = y.shift(1).rolling(14, min_periods=1).mean().bfill()
    work["rolling_mean_30"] = y.shift(1).rolling(30, min_periods=1).mean().bfill()
    work["rolling_std_7"] = y.shift(1).rolling(7, min_periods=1).std().fillna(0.0)
    return work


FEATURE_COLS = [
    "t",
    "sin_dow",
    "cos_dow",
    "sin_doy",
    "cos_doy",
    "lag_1",
    "lag_7",
    "lag_14",
    "rolling_mean_7",
    "rolling_mean_14",
    "rolling_mean_30",
    "rolling_std_7",
    "machine_operating_hours",
    "maintenance_events_count",
]


def _fit_and_select_model(featured_df: pd.DataFrame) -> tuple[Any, str, dict[str, float]]:
    """Train candidate regression models on chronological split and pick lowest RMSE."""
    X = featured_df[FEATURE_COLS].values
    y = featured_df["quantity_used"].astype(float).values

    split_idx = max(int(len(featured_df) * 0.8), len(featured_df) - 30)
    split_idx = min(max(split_idx, 10), len(featured_df) - 5)

    X_train, X_val = X[:split_idx], X[split_idx:]
    y_train, y_val = y[:split_idx], y[split_idx:]

    if SKLEARN_AVAILABLE:
        candidates = {
            "RandomForestRegressor": RandomForestRegressor(
                n_estimators=120,
                max_depth=8,
                min_samples_leaf=2,
                random_state=42,
            ),
            "RidgeRegression": Pipeline(
                [("scaler", StandardScaler()), ("ridge", Ridge(alpha=2.0))]
            ),
        }
    else:
        candidates = {
            "RidgeRegression (NumPy)": _NumpyRidgeEstimator(alpha=2.0),
            "RegularizedLinearTrend (NumPy)": _NumpyRidgeEstimator(alpha=10.0),
        }

    best_name = next(iter(candidates))
    best_model = None
    best_metrics = {"mae": 0.0, "rmse": float("inf"), "r2": 0.0}

    for name, estimator in candidates.items():
        estimator.fit(X_train, y_train)
        preds = np.clip(estimator.predict(X_val), 0.0, None)
        metrics = _compute_metrics(y_val, preds)
        if metrics["rmse"] < best_metrics["rmse"]:
            best_name = name
            best_model = estimator
            best_metrics = metrics

    # Refit winning estimator on all historical samples for future projections
    best_model.fit(X, y)
    return best_model, best_name, best_metrics


def _recursive_forecast(
    model: Any,
    history_df: pd.DataFrame,
    max_horizon: int = 90,
) -> list[dict[str, Any]]:
    """Forecast daily demand recursively so lag and rolling features stay consistent."""
    history = history_df.sort_values("demand_date").copy()
    history["demand_date"] = pd.to_datetime(history["demand_date"])

    qty_series = list(history["quantity_used"].astype(float).values)
    avg_op_hours = float(history["machine_operating_hours"].tail(30).mean() or 0.0)
    avg_maint_rate = float(history["maintenance_events_count"].tail(30).mean() or 0.0)

    last_date = history["demand_date"].iloc[-1].date()
    start_t = float(len(qty_series))

    daily_forecasts: list[dict[str, Any]] = []
    for step in range(1, max_horizon + 1):
        target_date = last_date + timedelta(days=step)
        dow = float(target_date.weekday())
        doy = float(target_date.timetuple().tm_yday)

        lag_1 = qty_series[-1]
        lag_7 = qty_series[-7] if len(qty_series) >= 7 else float(np.mean(qty_series))
        lag_14 = qty_series[-14] if len(qty_series) >= 14 else float(np.mean(qty_series))
        r7 = float(np.mean(qty_series[-7:]))
        r14 = float(np.mean(qty_series[-14:]))
        r30 = float(np.mean(qty_series[-30:]))
        s7 = float(np.std(qty_series[-7:])) if len(qty_series) >= 2 else 0.0

        row = np.array(
            [
                [
                    start_t + step - 1,
                    math.sin(2 * math.pi * dow / 7.0),
                    math.cos(2 * math.pi * dow / 7.0),
                    math.sin(2 * math.pi * doy / 365.25),
                    math.cos(2 * math.pi * doy / 365.25),
                    lag_1,
                    lag_7,
                    lag_14,
                    r7,
                    r14,
                    r30,
                    s7,
                    avg_op_hours,
                    avg_maint_rate,
                ]
            ]
        )
        pred = float(max(0.0, model.predict(row)[0]))
        qty_series.append(pred)
        daily_forecasts.append(
            {"date": target_date.isoformat(), "predicted_qty": round(pred, 2)}
        )

    return daily_forecasts


def _calculate_suggested_reorder(part: SparePart, predicted_demand: float, horizon: int) -> int:
    """Compute recommended reorder quantity using demand, lead-time, and safety stock."""
    daily_rate = predicted_demand / max(horizon, 1)
    lead_time_demand = daily_rate * max(part.lead_time_days, 1)
    safety_buffer = max(part.minimum_stock, math.ceil(lead_time_demand * 0.5))
    target_level = math.ceil(predicted_demand + safety_buffer)
    shortfall = max(0, target_level - part.current_stock)
    if part.current_stock <= part.reorder_point and shortfall == 0:
        shortfall = max(0, part.reorder_point - part.current_stock + math.ceil(lead_time_demand))
    return int(shortfall)


def forecast_spare_part(part: SparePart, persist: bool = True) -> dict[str, Any]:
    """Generate 7, 30, and 90-day demand predictions for a single spare part."""
    records = (
        HistoricalDemand.query.filter_by(spare_part_id=part.id)
        .order_by(HistoricalDemand.demand_date.asc())
        .all()
    )

    recorded_count = sum(1 for r in records if r.data_source == "recorded")
    demo_count = sum(1 for r in records if r.data_source == "demonstration")
    forecast_basis = (
        "validated_production_data"
        if recorded_count >= 60 and demo_count == 0
        else "demonstration_data"
    )

    if len(records) < MIN_ML_SAMPLES:
        avg_daily = (
            float(np.mean([r.quantity_used for r in records])) if records else 0.25
        )
        std_daily = float(np.std([r.quantity_used for r in records])) if len(records) > 1 else 0.1
        model_name = "MovingAverageBaseline (Insufficient History)"
        metrics = {"mae": round(std_daily, 4), "rmse": round(std_daily * 1.15, 4), "r2": 0.0}
        confidence = 45.0 if records else 25.0
        base_date = records[-1].demand_date if records else date.today()
        daily_series = [
            {
                "date": (base_date + timedelta(days=i)).isoformat(),
                "predicted_qty": round(max(0.0, avg_daily), 2),
            }
            for i in range(1, 91)
        ]
    else:
        raw_df = pd.DataFrame(
            [
                {
                    "demand_date": r.demand_date,
                    "quantity_used": r.quantity_used,
                    "machine_operating_hours": float(r.machine_operating_hours or 0),
                    "maintenance_events_count": int(r.maintenance_events_count or 0),
                }
                for r in records
            ]
        )
        featured = _build_feature_frame(raw_df)
        model, model_name, metrics = _fit_and_select_model(featured)
        daily_series = _recursive_forecast(model, raw_df, max_horizon=90)

        mean_qty = max(float(raw_df["quantity_used"].mean()), 0.5)
        nrmse = min(metrics["rmse"] / mean_qty, 1.0)
        confidence = round(max(35.0, min(96.0, (1.0 - 0.55 * nrmse) * 100.0)), 2)

    horizon_summaries: dict[int, dict[str, Any]] = {}
    now_utc = datetime.now(timezone.utc)

    for h in HORIZONS:
        total_pred = round(sum(item["predicted_qty"] for item in daily_series[:h]), 2)
        reorder_qty = _calculate_suggested_reorder(part, total_pred, h)
        horizon_summaries[h] = {
            "horizon_days": h,
            "predicted_demand": total_pred,
            "suggested_reorder_qty": reorder_qty,
        }
        if persist:
            pred_row = DemandPrediction(
                spare_part_id=part.id,
                prediction_date=now_utc,
                horizon_days=h,
                predicted_demand=total_pred,
                suggested_reorder_qty=reorder_qty,
                confidence_score=confidence,
                model_name=model_name,
                mae_score=metrics["mae"],
                rmse_score=metrics["rmse"],
                r2_score=metrics["r2"],
                forecast_basis=forecast_basis,
                training_samples=len(records),
            )
            db.session.add(pred_row)

    if persist:
        db.session.commit()

    recent_history = [
        {"date": r.demand_date.isoformat(), "actual_qty": r.quantity_used}
        for r in records[-45:]
    ]

    return {
        "spare_part": part.to_dict(),
        "model_name": model_name,
        "metrics": metrics,
        "confidence_score": confidence,
        "training_samples": len(records),
        "forecast_basis": forecast_basis,
        "basis_notice": (
            "Forecast trained on demonstration historical consumption data; validate with live plant consumption logs before automated procurement."
            if forecast_basis == "demonstration_data"
            else "Forecast trained on validated plant consumption records."
        ),
        "horizons": horizon_summaries,
        "daily_forecast": daily_series,
        "recent_history": recent_history,
    }


def forecast_all_parts(persist: bool = True) -> list[dict[str, Any]]:
    """Run demand forecasting across all spare parts in the database."""
    parts = SparePart.query.order_by(SparePart.part_number.asc()).all()
    if persist:
        DemandPrediction.query.delete()
        db.session.commit()
    results = [forecast_spare_part(part, persist=persist) for part in parts]
    return results
