from datetime import date, datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class ErrorResponse(BaseModel):
    error: str = Field(..., description="Machine-readable error code")
    detail: Any = Field(..., description="Human-readable error explanation or validation details")
    path: str = Field(..., description="Request path")
    timestamp: datetime = Field(..., description="UTC timestamp of the error")
    request_id: Optional[str] = Field(None, description="Correlation request ID")


class DatabaseHealthStatus(BaseModel):
    status: str
    dialect: str
    fallback_active: bool
    latency_ms: float
    postgresql_configured: Optional[bool] = None
    postgresql_error: Optional[str] = None
    error: Optional[str] = None


class RedisHealthStatus(BaseModel):
    status: str
    mode: str
    latency_ms: float
    reason: Optional[str] = None


class HealthCheckResponse(BaseModel):
    status: str
    version: str
    system_time: str
    database: DatabaseHealthStatus
    redis: RedisHealthStatus
    scheduler_active: bool
    scheduler_telemetry: Dict[str, Any]
    services: Dict[str, str]
    ml_runtime: Optional[Dict[str, Any]] = None


class SituationRoomTelemetryResponse(BaseModel):
    country_name: str
    date: date
    active_cases: int
    cumulative_cases: int
    cumulative_deaths: int
    daily_new_cases: int
    daily_new_deaths: int
    recovered_cases: int
    transmission_rate: Optional[float]
    threat_level: str


class VaccinationHistoryResponse(BaseModel):
    date: date
    doses_administered: int
    people_vaccinated: int
    people_fully_vaccinated: int
    population_vaccinated_pct: float
    projected_herd_immunity_date: Optional[date]


class ForecastCountryResponse(BaseModel):
    forecast_date: date
    target_date: date
    predicted_cases: int
    predicted_deaths: Optional[int]
    confidence_lower: int
    confidence_upper: int
    model_name: str
    trend_explanation: Optional[str]


class ForecastListResponse(ForecastCountryResponse):
    model_config = ConfigDict(from_attributes=True)

    country_code: str
    country_name: str


class PandemicHistoryResponse(BaseModel):
    date: date
    active_cases: int
    cumulative_cases: int
    cumulative_deaths: int
    daily_new_cases: int
    daily_new_deaths: int
    recovered_cases: int
    transmission_rate: Optional[float]
    threat_level: str
