"""
Analytics module for the AI Warehouse Assistant.

Provides:
- FSN analysis (Fast / Slow / Non-Moving classification)
- Simple demand forecasting per product (trend + moving-average projection)
- Reorder point / days-until-stockout estimation
"""

import numpy as np
import pandas as pd

DAY_COLS = [str(i) for i in range(1, 32)]


def add_movement_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """Compute movement-frequency and intensity metrics per product."""
    d = df.copy()
    daily = d[DAY_COLS].astype(float)

    d["Active_Days"] = (daily > 0).sum(axis=1)
    d["Avg_Daily_Dispatch"] = daily.mean(axis=1)
    d["Max_Single_Day_Dispatch"] = daily.max(axis=1)

    # Simple linear trend across the month (slope of dispatch over days 1-31)
    days = np.arange(1, 32)

    def _slope(row):
        y = row.values.astype(float)
        if np.all(y == 0):
            return 0.0
        # least-squares slope
        A = np.vstack([days, np.ones(len(days))]).T
        m, _ = np.linalg.lstsq(A, y, rcond=None)[0]
        return m

    d["Trend_Slope"] = daily.apply(_slope, axis=1)
    return d


def classify_fsn(df: pd.DataFrame) -> pd.DataFrame:
    """
    Classify each product as Fast / Slow / Non-Moving based on this
    month's dispatch activity:
      - Non-Moving: zero dispatch all month
      - Fast-Moving: top third of movers by total dispatch (active_days >= 5)
      - Slow-Moving: everything else with some activity
    """
    d = add_movement_metrics(df)

    movers = d[d["Dispatch"] > 0].copy()
    if len(movers):
        fast_threshold = movers["Dispatch"].quantile(0.67)
    else:
        fast_threshold = 0

    def _label(row):
        if row["Dispatch"] <= 0:
            return "Non-Moving"
        if row["Dispatch"] >= fast_threshold and row["Active_Days"] >= 3:
            return "Fast-Moving"
        return "Slow-Moving"

    d["FSN_Category"] = d.apply(_label, axis=1)
    return d


def forecast_next_period(df: pd.DataFrame, period_days: int = 30) -> pd.DataFrame:
    """
    Add a simple next-period demand forecast per product using a blend of
    the monthly average daily dispatch and the observed trend slope
    (basic trend-adjusted moving-average forecast — transparent and
    explainable for a report, not a black-box model).
    """
    d = df.copy()
    if "Avg_Daily_Dispatch" not in d.columns:
        d = add_movement_metrics(d)

    # Trend-adjusted forecast: avg daily rate + half the slope's cumulative effect
    d["Forecast_Next_Period_Demand"] = (
        (d["Avg_Daily_Dispatch"] + d["Trend_Slope"] * 15) * period_days
    ).clip(lower=0).round(0)

    # Days until stockout at current average consumption rate
    def _days_left(row):
        if row["Avg_Daily_Dispatch"] <= 0:
            return np.inf
        return row["Closing_Balance"] / row["Avg_Daily_Dispatch"]

    d["Est_Days_Until_Stockout"] = d.apply(_days_left, axis=1)

    # Reorder flag: fast/slow movers projected to run out within the period
    d["Reorder_Recommended"] = (
        (d["Est_Days_Until_Stockout"] <= period_days)
        & (d["Avg_Daily_Dispatch"] > 0)
    )

    # Suggested reorder quantity: cover forecasted demand plus a small safety buffer (20%)
    d["Suggested_Reorder_Qty"] = np.where(
        d["Reorder_Recommended"],
        (d["Forecast_Next_Period_Demand"] * 1.2 - d["Closing_Balance"]).clip(lower=0).round(0),
        0,
    )
    return d


def full_analysis(df: pd.DataFrame, period_days: int = 30) -> pd.DataFrame:
    """Run FSN classification + forecasting in one call."""
    d = classify_fsn(df)
    d = forecast_next_period(d, period_days=period_days)
    return d
