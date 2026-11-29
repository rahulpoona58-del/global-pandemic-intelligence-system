import math
from datetime import date as datetime_date, datetime, timezone
from typing import Any, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class IngestionBaseModel(BaseModel):
    """
    Common base configurations for ETL validators.
    """
    model_config = ConfigDict(
        coerce_numbers_to_str=False,
        populate_by_name=True,
    )


class InboundPandemicMetric(IngestionBaseModel):
    country_code: str = Field(..., description="ISO 3166-1 alpha-3 code")
    date: datetime_date = Field(..., description="Observation date")
    active_cases: int = Field(default=0, ge=0)
    cumulative_cases: int = Field(default=0, ge=0)
    cumulative_deaths: int = Field(default=0, ge=0)
    daily_new_cases: int = Field(default=0, ge=0)
    daily_new_deaths: int = Field(default=0, ge=0)
    recovered_cases: int = Field(default=0, ge=0)
    transmission_rate: float | None = Field(default=None, ge=0.0, le=10.0)
    threat_level: str = Field(default="LOW")
    disease: str = Field(default="COVID-19", min_length=1, max_length=100)
    source_name: Optional[str] = Field(default=None, max_length=150)
    source_url: Optional[str] = Field(default=None, max_length=500)
    collected_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @field_validator("country_code")
    @classmethod
    def normalize_country_code(cls, v: str) -> str:
        code = v.strip().upper()
        if len(code) != 3:
            raise ValueError(f"Country code must be exactly 3 characters, got '{v}'")
        return code

    @field_validator("date")
    @classmethod
    def validate_date_not_future(cls, v: datetime_date) -> datetime_date:
        if v > datetime_date.today():
            raise ValueError("Report date cannot be in the future")
        return v

    @field_validator("threat_level")
    @classmethod
    def validate_threat_level(cls, v: str) -> str:
        level = v.strip().upper()
        allowed = {"LOW", "ELEVATED", "HIGH", "CRITICAL"}
        if level not in allowed:
            return "LOW"
        return level

    @model_validator(mode="before")
    @classmethod
    def clean_nulls_and_nans(cls, data: Any) -> Any:
        """Sanitizes raw rows containing NaN or string nulls."""
        if not isinstance(data, dict):
            return data

        for key, val in list(data.items()):
            if val is None or (isinstance(val, float) and math.isnan(val)) or val in ("", "NaN", "null", "NULL"):
                if key in ["active_cases", "cumulative_cases", "cumulative_deaths", "daily_new_cases", "daily_new_deaths", "recovered_cases"]:
                    data[key] = 0
                elif key in ["transmission_rate"]:
                    data[key] = None
                elif key in ["threat_level"]:
                    data[key] = "LOW"
        return data


class InboundVaccinationMetric(IngestionBaseModel):
    country_code: str = Field(..., description="ISO 3166-1 alpha-3 code")
    date: datetime_date = Field(..., description="Observation date")
    doses_administered: int = Field(default=0, ge=0)
    people_vaccinated: int = Field(default=0, ge=0)
    people_fully_vaccinated: int = Field(default=0, ge=0)
    population_vaccinated_pct: float = Field(default=0.0, ge=0.0, le=100.0)
    disease: str = Field(default="COVID-19", min_length=1, max_length=100)
    source_name: Optional[str] = Field(default=None, max_length=150)
    source_url: Optional[str] = Field(default=None, max_length=500)
    collected_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @field_validator("country_code")
    @classmethod
    def normalize_country_code(cls, v: str) -> str:
        code = v.strip().upper()
        if len(code) != 3:
            raise ValueError(f"Country code must be exactly 3 characters, got '{v}'")
        return code

    @field_validator("date")
    @classmethod
    def validate_date_not_future(cls, v: datetime_date) -> datetime_date:
        if v > datetime_date.today():
            raise ValueError("Report date cannot be in the future")
        return v

    @model_validator(mode="before")
    @classmethod
    def clean_nulls_and_nans(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data

        for key, val in list(data.items()):
            if val is None or (isinstance(val, float) and math.isnan(val)) or val in ("", "NaN", "null", "NULL"):
                if key in ["doses_administered", "people_vaccinated", "people_fully_vaccinated"]:
                    data[key] = 0
                elif key in ["population_vaccinated_pct"]:
                    data[key] = 0.0
        return data


class InboundHealthcareCapacity(IngestionBaseModel):
    country_code: str = Field(..., description="ISO 3166-1 alpha-3 code")
    date: datetime_date = Field(..., description="Observation date")
    total_icu_beds: int = Field(..., gt=0)
    occupied_icu_beds: int = Field(default=0, ge=0)
    ventilator_utilization_rate: float = Field(default=0.0, ge=0.0, le=1.0)
    ppe_supply_days: int | None = Field(default=None, ge=0)
    healthcare_workers_infected: int = Field(default=0, ge=0)
    hospital_stress_index: float = Field(default=0.0, ge=0.0, le=100.0)

    @field_validator("country_code")
    @classmethod
    def normalize_country_code(cls, v: str) -> str:
        code = v.strip().upper()
        if len(code) != 3:
            raise ValueError(f"Country code must be exactly 3 characters, got '{v}'")
        return code

    @field_validator("date")
    @classmethod
    def validate_date_not_future(cls, v: datetime_date) -> datetime_date:
        if v > datetime_date.today():
            raise ValueError("Report date cannot be in the future")
        return v

    @model_validator(mode="after")
    def validate_occupied_less_than_total(self) -> "InboundHealthcareCapacity":
        if self.occupied_icu_beds > self.total_icu_beds:
            self.total_icu_beds = self.occupied_icu_beds
        return self

    @model_validator(mode="before")
    @classmethod
    def clean_nulls_and_nans(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data

        for key, val in list(data.items()):
            if val is None or (isinstance(val, float) and math.isnan(val)) or val in ("", "NaN", "null", "NULL"):
                if key in ["occupied_icu_beds", "healthcare_workers_infected"]:
                    data[key] = 0
                elif key in ["total_icu_beds"]:
                    data[key] = 1000
                elif key in ["ventilator_utilization_rate"]:
                    data[key] = 0.0
                elif key in ["ppe_supply_days"]:
                    data[key] = None
                elif key in ["hospital_stress_index"]:
                    data[key] = 0.0
        return data


class InboundPublicHealthRecord(IngestionBaseModel):
    """
    Canonical validator for multi-disease surveillance & epidemiologic observations.
    Requires provenance (source_name, collected_at), observation_date, region, and disease.
    """
    source_name: str = Field(..., min_length=1, max_length=150)
    source_url: Optional[str] = Field(default=None, max_length=500)
    collected_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    observation_date: datetime_date
    observation_granularity: str = Field(default="DAY", pattern="^(DAY|WEEK|YEAR)$")
    country_code: Optional[str] = Field(default=None, max_length=10)
    country_or_region: str = Field(..., min_length=1, max_length=150)
    disease: str = Field(..., min_length=1, max_length=100)
    pathogen: Optional[str] = Field(default=None, max_length=100)
    new_cases: Optional[int] = Field(default=None, ge=0)
    cumulative_cases: Optional[int] = Field(default=None, ge=0)
    active_cases: Optional[int] = Field(default=None, ge=0)
    new_deaths: Optional[int] = Field(default=None, ge=0)
    cumulative_deaths: Optional[int] = Field(default=None, ge=0)
    recovered_cases: Optional[int] = Field(default=None, ge=0)
    people_vaccinated: Optional[int] = Field(default=None, ge=0)
    icu_patients: Optional[int] = Field(default=None, ge=0)
    transmission_rate: Optional[float] = Field(default=None, ge=0.0, le=10.0)
    notes: Optional[str] = Field(default=None, max_length=1000)

    @field_validator("observation_date")
    @classmethod
    def validate_observation_date(cls, v: datetime_date) -> datetime_date:
        if v > datetime.now(timezone.utc).date():
            raise ValueError("Observation date cannot be in the future")
        return v

    @field_validator("country_code")
    @classmethod
    def validate_optional_code(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        cleaned = v.strip().upper()
        if not cleaned:
            return None
        if len(cleaned) < 2 or len(cleaned) > 10:
            raise ValueError(f"Invalid country/region code '{v}'")
        return cleaned


class InboundNewsReport(IngestionBaseModel):
    """Validator for normalized disease outbreak news & surveillance bulletins."""
    title: str = Field(..., min_length=1, max_length=255)
    content: str = Field(..., min_length=1)
    disease: Optional[str] = Field(default=None, max_length=100)
    pathogen: Optional[str] = Field(default=None, max_length=100)
    country: Optional[str] = Field(default=None, max_length=100)
    state: Optional[str] = Field(default=None, max_length=100)
    city: Optional[str] = Field(default=None, max_length=100)
    publication_date: datetime
    report_date: Optional[datetime] = None
    reported_cases: Optional[int] = Field(default=None, ge=0)
    reported_deaths: Optional[int] = Field(default=None, ge=0)
    source: str = Field(..., min_length=1, max_length=150)
    url: Optional[str] = Field(default=None, max_length=500)
    language: str = Field(default="en", max_length=10)
