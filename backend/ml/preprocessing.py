"""
Shared Time-Series Validation, Date Alignment, and Missing-Value Handling Utilities
for LSTM Forecasting, Prophet Time-Series Forecasting, and Anomaly Detection.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Iterable, Optional, Sequence

import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from backend.database.models import Country, HealthcareCapacity, PandemicMetric, VaccinationMetric

logger = logging.getLogger("MLPreprocessing")


class TimeSeriesValidationError(ValueError):
    """Raised when time-series input fails structural or numeric validation."""


@dataclass
class PreparedSeriesReport:
    df: pd.DataFrame
    raw_points: int
    aligned_points: int
    missing_dates_filled: int
    missing_values_imputed: int
    duplicate_dates_collapsed: int
    negative_values_clamped: int


def validate_and_align_univariate_series(
    dates: Sequence[date],
    values: Sequence[Optional[float]],
    *,
    min_observed_points: int = 2,
    max_gap_fill_limit: int = 7,
) -> PreparedSeriesReport:
    """
    Validates dates/values, removes NaNs where unrecoverable, collapses duplicate dates,
    reindexes across a continuous daily grid to handle missing dates cleanly, and performs
    bounded deterministic interpolation for short interior gaps without fabricating long series.
    """
    if len(dates) != len(values):
        raise TimeSeriesValidationError(
            f"Date length ({len(dates)}) does not match value length ({len(values)})."
        )
    if len(dates) == 0:
        raise TimeSeriesValidationError("Time-series input cannot be empty.")

    frame = pd.DataFrame({"ds": pd.to_datetime(list(dates), errors="coerce"), "y": list(values)})
    if frame["ds"].isna().any():
        raise TimeSeriesValidationError("Time-series contains unparseable date entries.")

    frame["y"] = pd.to_numeric(frame["y"], errors="coerce")
    neg_mask = frame["y"] < 0
    negative_clamped = int(neg_mask.sum())
    if negative_clamped > 0:
        frame.loc[neg_mask, "y"] = 0.0

    raw_count = len(frame)
    frame = frame.sort_values("ds").reset_index(drop=True)
    duplicate_count = int(frame.duplicated(subset=["ds"]).sum())
    if duplicate_count > 0:
        frame = frame.groupby("ds", as_index=False)["y"].mean()

    observed_before = int(frame["y"].notna().sum())
    if observed_before < min_observed_points:
        raise TimeSeriesValidationError(
            f"Insufficient valid non-null observations ({observed_before} < {min_observed_points})."
        )

    # Trim leading/trailing NaNs before aligning inner calendar grid
    first_valid = frame["y"].first_valid_index()
    last_valid = frame["y"].last_valid_index()
    frame = frame.loc[first_valid:last_valid].reset_index(drop=True)

    full_idx = pd.date_range(start=frame["ds"].min(), end=frame["ds"].max(), freq="D")
    missing_dates_count = max(0, len(full_idx) - len(frame))

    aligned = frame.set_index("ds").reindex(full_idx)
    aligned.index.name = "ds"
    missing_vals_before = int(aligned["y"].isna().sum())

    # Bounded linear interpolation on gaps + explicit forward-fill if gaps exceed limit
    aligned["is_observed"] = aligned["y"].notna()
    aligned["y"] = aligned["y"].interpolate(method="linear", limit=max_gap_fill_limit, limit_area="inside")
    if aligned["y"].isna().any():
        aligned["y"] = aligned["y"].ffill().bfill()

    aligned = aligned.reset_index()
    aligned["y"] = aligned["y"].clip(lower=0.0).astype(float)

    return PreparedSeriesReport(
        df=aligned[["ds", "y", "is_observed"]],
        raw_points=raw_count,
        aligned_points=len(aligned),
        missing_dates_filled=missing_dates_count,
        missing_values_imputed=missing_vals_before,
        duplicate_dates_collapsed=duplicate_count,
        negative_values_clamped=negative_clamped,
    )


def load_country_multivariate_dataframe(
    db: Session,
    country_code: str,
    *,
    end_date: Optional[date] = None,
    lookback_days: Optional[int] = None,
) -> tuple[Optional[Country], Optional[pd.DataFrame], dict]:
    """
    Loads multivariate daily epidemiologic series for a country using LEFT joins on
    PandemicMetric so missing VaccinationMetric or HealthcareCapacity days do not silently
    drop valid case/death rows. Reindexes continuous calendar dates and imputes short gaps cleanly.
    """
    country = db.query(Country).filter(Country.code == country_code.upper()).first()
    if not country:
        return None, None, {"error": f"Country '{country_code}' not registered."}

    pm_query = db.query(PandemicMetric).filter(PandemicMetric.country_id == country.id)
    if end_date:
        pm_query = pm_query.filter(PandemicMetric.date <= end_date)
    if lookback_days and end_date:
        pm_query = pm_query.filter(PandemicMetric.date >= end_date - timedelta(days=lookback_days - 1))

    pm_rows = pm_query.order_by(PandemicMetric.date.asc()).all()
    if not pm_rows:
        return country, None, {"error": f"No PandemicMetric observations for '{country.code}'."}

    min_d = pm_rows[0].date
    max_d = pm_rows[-1].date

    vax_rows = (
        db.query(VaccinationMetric)
        .filter(
            VaccinationMetric.country_id == country.id,
            VaccinationMetric.date >= min_d,
            VaccinationMetric.date <= max_d,
        )
        .all()
    )
    vax_by_date = {v.date: v for v in vax_rows}

    hc_rows = (
        db.query(HealthcareCapacity)
        .filter(
            HealthcareCapacity.country_id == country.id,
            HealthcareCapacity.date >= min_d,
            HealthcareCapacity.date <= max_d,
        )
        .all()
    )
    hc_by_date = {h.date: h for h in hc_rows}

    records = []
    for pm in pm_rows:
        vx = vax_by_date.get(pm.date)
        hc = hc_by_date.get(pm.date)
        icu_occ = None
        icu_total = None
        if hc and hc.total_icu_beds and hc.total_icu_beds > 0:
            icu_occ = float(hc.occupied_icu_beds)
            icu_total = float(hc.total_icu_beds)
        records.append(
            {
                "ds": pd.Timestamp(pm.date),
                "active_cases": float(max(0, pm.active_cases or 0)),
                "daily_new_cases": float(max(0, pm.daily_new_cases or 0)),
                "daily_new_deaths": float(max(0, pm.daily_new_deaths or 0)),
                "vaccination_pct": float(vx.population_vaccinated_pct) if vx else np.nan,
                "doses_administered": float(vx.doses_administered) if vx else np.nan,
                "occupied_icu_beds": icu_occ if icu_occ is not None else np.nan,
                "total_icu_beds": icu_total if icu_total is not None else np.nan,
                "pm_observed": True,
            }
        )

    raw_df = pd.DataFrame(records).sort_values("ds").drop_duplicates(subset=["ds"], keep="last")
    full_idx = pd.date_range(start=raw_df["ds"].min(), end=raw_df["ds"].max(), freq="D")
    missing_dates = max(0, len(full_idx) - len(raw_df))

    df = raw_df.set_index("ds").reindex(full_idx)
    df.index.name = "ds"
    df["pm_observed"] = df["pm_observed"].eq(True).astype(bool)

    # Interpolate short gaps in epidemiological & auxiliary metrics transparently
    for col in ("active_cases", "daily_new_cases", "daily_new_deaths"):
        df[col] = df[col].interpolate(method="linear", limit=7).ffill().bfill().clip(lower=0.0)

    # For vaccination/ICU, forward-fill / linear-interpolate only if at least one observation exists, else 0.0
    aux_flags = {}
    for col in ("vaccination_pct", "doses_administered", "occupied_icu_beds", "total_icu_beds"):
        has_obs = bool(df[col].notna().any())
        aux_flags[col] = has_obs
        if has_obs:
            df[col] = df[col].interpolate(method="linear", limit=14).ffill().bfill().clip(lower=0.0)
        else:
            df[col] = 0.0

    df["icu_occupancy_rate"] = np.where(
        df["total_icu_beds"] > 0,
        (df["occupied_icu_beds"] / df["total_icu_beds"]).clip(0.0, 1.0),
        0.0,
    )
    df = df.reset_index().rename(columns={"index": "ds"})

    meta = {
        "raw_observed_days": len(raw_df),
        "aligned_calendar_days": len(df),
        "missing_dates_interpolated": missing_dates,
        "has_vaccination_telemetry": aux_flags["vaccination_pct"],
        "has_healthcare_telemetry": aux_flags["occupied_icu_beds"],
        "start_date": min_d.isoformat(),
        "end_date": max_d.isoformat(),
    }
    return country, df, meta
