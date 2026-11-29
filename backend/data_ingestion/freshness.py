"""
Data Freshness & Availability Monitoring for the Global Pandemic Intelligence System.
Tracks per-source availability, last successful update timestamps, observation freshness lag,
duplicate/validation counts, and explicit unavailability banners without masking failures.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.database.models import (
    IngestionHistory,
    IntelligenceSource,
    NewsReport,
    PandemicMetric,
    PublicHealthRecord,
    VaccinationMetric,
)

DEFAULT_STALE_THRESHOLD_HOURS = 48.0


def _ensure_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def compute_source_freshness(
    db: Session,
    stale_threshold_hours: float = DEFAULT_STALE_THRESHOLD_HOURS,
) -> Dict[str, Any]:
    """
    Computes live availability and data freshness status across all monitored ingestion sources.
    Clearly separates last attempted status from last successful update when a source is unavailable.
    """
    now = datetime.now(timezone.utc)
    sources = db.query(IntelligenceSource).order_by(IntelligenceSource.source_type.asc(), IntelligenceSource.name.asc()).all()

    # Pre-aggregate record counts and latest observation dates by source_name
    phr_stats = {
        row[0]: {"count": int(row[1]), "latest_obs": row[2], "latest_collected": _ensure_utc(row[3])}
        for row in db.query(
            PublicHealthRecord.source_name,
            func.count(PublicHealthRecord.id),
            func.max(PublicHealthRecord.observation_date),
            func.max(PublicHealthRecord.collected_at),
        )
        .group_by(PublicHealthRecord.source_name)
        .all()
    }
    pm_stats = {
        row[0]: {"count": int(row[1]), "latest_obs": row[2]}
        for row in db.query(
            PandemicMetric.source_name,
            func.count(PandemicMetric.id),
            func.max(PandemicMetric.date),
        )
        .filter(PandemicMetric.source_name.isnot(None))
        .group_by(PandemicMetric.source_name)
        .all()
    }
    vm_stats = {
        row[0]: {"count": int(row[1]), "latest_obs": row[2]}
        for row in db.query(
            VaccinationMetric.source_name,
            func.count(VaccinationMetric.id),
            func.max(VaccinationMetric.date),
        )
        .filter(VaccinationMetric.source_name.isnot(None))
        .group_by(VaccinationMetric.source_name)
        .all()
    }
    news_stats = {
        row[0]: {"count": int(row[1]), "latest_collected": _ensure_utc(row[2])}
        for row in db.query(
            NewsReport.source,
            func.count(NewsReport.id),
            func.max(NewsReport.retrieval_time),
        )
        .group_by(NewsReport.source)
        .all()
    }
    news_provider_stats = {
        row[0]: {"count": int(row[1]), "latest_collected": _ensure_utc(row[2])}
        for row in db.query(
            NewsReport.provider,
            func.count(NewsReport.id),
            func.max(NewsReport.retrieval_time),
        )
        .filter(NewsReport.provider.isnot(None))
        .group_by(NewsReport.provider)
        .all()
    }

    source_reports: List[Dict[str, Any]] = []
    available_count = 0
    unavailable_sources: List[str] = []
    stale_sources: List[str] = []
    last_global_success: Optional[datetime] = None

    for src in sources:
        latest_run = (
            db.query(IngestionHistory)
            .filter(IngestionHistory.source_id == src.id)
            .order_by(IngestionHistory.ingested_at.desc())
            .first()
        )
        last_success_run = (
            db.query(IngestionHistory)
            .filter(
                IngestionHistory.source_id == src.id,
                IngestionHistory.status == "SUCCESS",
            )
            .order_by(IngestionHistory.ingested_at.desc())
            .first()
        )

        last_success_dt = _ensure_utc(last_success_run.ingested_at) if last_success_run else None
        last_attempt_dt = _ensure_utc(latest_run.ingested_at) if latest_run else None
        if last_success_dt and (last_global_success is None or last_success_dt > last_global_success):
            last_global_success = last_success_dt

        freshness_hours: Optional[float] = None
        if last_success_dt:
            freshness_hours = round((now - last_success_dt).total_seconds() / 3600.0, 2)

        is_stale = freshness_hours is not None and freshness_hours > stale_threshold_hours

        if latest_run is None:
            availability = "NEVER_SYNCED"
        elif latest_run.status == "SUCCESS":
            availability = "STALE" if is_stale else "AVAILABLE"
        elif latest_run.status == "RATE_LIMITED":
            availability = "RATE_LIMITED"
        else:
            availability = "UNAVAILABLE"

        if availability == "AVAILABLE":
            available_count += 1
        elif availability in ("UNAVAILABLE", "RATE_LIMITED"):
            unavailable_sources.append(src.name)
        if is_stale:
            stale_sources.append(src.name)

        p_info = phr_stats.get(src.name, {})
        pm_info = pm_stats.get(src.name, {})
        vm_info = vm_stats.get(src.name, {})
        provider_key = src.name[:-5] if src.name.endswith(" Feed") else src.name
        n_info = news_stats.get(src.name) or news_provider_stats.get(provider_key, {})

        obs_candidates = [
            d
            for d in (
                latest_run.latest_observation_date if latest_run else None,
                last_success_run.latest_observation_date if last_success_run else None,
                p_info.get("latest_obs"),
                pm_info.get("latest_obs"),
                vm_info.get("latest_obs"),
            )
            if d is not None
        ]
        latest_obs_date = max(obs_candidates).isoformat() if obs_candidates else None

        total_records = (
            p_info.get("count", 0)
            + pm_info.get("count", 0)
            + vm_info.get("count", 0)
            + n_info.get("count", 0)
        )

        if availability in ("UNAVAILABLE", "RATE_LIMITED"):
            last_ok_label = last_success_dt.isoformat() if last_success_dt else "never"
            err_label = latest_run.error_message if latest_run and latest_run.error_message else "upstream error"
            status_message = (
                f"Source {availability} ({err_label}). "
                f"Last successful update: {last_ok_label}."
            )
        elif availability == "STALE":
            status_message = (
                f"Data STALE ({freshness_hours:.1f}h old > {stale_threshold_hours:.0f}h threshold). "
                f"Last successful update: {last_success_dt.isoformat() if last_success_dt else 'never'}."
            )
        elif availability == "NEVER_SYNCED":
            status_message = "Source registered but not yet synchronized."
        else:
            status_message = (
                f"Source AVAILABLE and fresh ({freshness_hours:.2f}h since update)."
                if freshness_hours is not None
                else "Source AVAILABLE."
            )

        source_reports.append(
            {
                "source_name": src.name,
                "source_type": src.source_type,
                "source_url": src.url,
                "is_active": src.is_active,
                "availability_status": availability,
                "is_stale": is_stale,
                "freshness_age_hours": freshness_hours,
                "last_successful_update": last_success_dt.isoformat() if last_success_dt else None,
                "last_attempt_timestamp": last_attempt_dt.isoformat() if last_attempt_dt else None,
                "last_attempt_status": latest_run.status if latest_run else None,
                "last_error": latest_run.error_message if latest_run else None,
                "latest_observation_date": latest_obs_date,
                "last_run_records_persisted": latest_run.records_count if latest_run else 0,
                "last_run_duplicates_skipped": latest_run.records_skipped_duplicates if latest_run else 0,
                "last_run_validation_rejected": latest_run.records_rejected_validation if latest_run else 0,
                "total_records_stored": total_records,
                "status_message": status_message,
            }
        )

    total_phr = db.query(func.count(PublicHealthRecord.id)).scalar() or 0
    total_sources = len(source_reports)
    if total_sources == 0:
        overall_availability = "UNCONFIGURED"
    elif unavailable_sources and available_count == 0:
        overall_availability = "UNAVAILABLE"
    elif unavailable_sources or stale_sources:
        overall_availability = "DEGRADED"
    elif available_count == total_sources:
        overall_availability = "HEALTHY"
    else:
        overall_availability = "PARTIAL"

    return {
        "overall_availability": overall_availability,
        "stale_threshold_hours": stale_threshold_hours,
        "checked_at": now.isoformat(),
        "last_successful_global_sync": last_global_success.isoformat() if last_global_success else None,
        "total_sources": total_sources,
        "available_sources": available_count,
        "unavailable_sources": unavailable_sources,
        "stale_sources": stale_sources,
        "total_public_health_records": int(total_phr),
        "sources": source_reports,
    }
