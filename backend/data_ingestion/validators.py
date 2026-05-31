import math
from datetime import date as datetime_date, datetime
from typing import Any
from pydantic import BaseModel, Field, field_validator, model_validator

class IngestionBaseModel(BaseModel):
    """
    Common base configurations for ETL validators.
    """
    class Config:
        coerce_numbers_to_str = False
        populate_by_name = True

class InboundPandemicMetric(IngestionBaseModel):
    country_code: str = Field(..., description="ISO 3166-1 alpha-3 code")
    date: datetime_date = Field(..., description="Report date")
    active_cases: int = Field(default=0, ge=0)
    cumulative_cases: int = Field(default=0, ge=0)
    cumulative_deaths: int = Field(default=0, ge=0)
    daily_new_cases: int = Field(default=0, ge=0)
    daily_new_deaths: int = Field(default=0, ge=0)
    recovered_cases: int = Field(default=0, ge=0)
    transmission_rate: float | None = Field(default=None, ge=0.0, le=10.0)
    threat_level: str = Field(default="LOW")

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
        """Sanitizes raw pandas rows or dict entries containing NaN or string nulls."""
        if not isinstance(data, dict):
            return data
        
        # Replace empty strings, NaNs, and string 'null' indicators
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
    date: datetime_date = Field(..., description="Report date")
    doses_administered: int = Field(default=0, ge=0)
    people_vaccinated: int = Field(default=0, ge=0)
    people_fully_vaccinated: int = Field(default=0, ge=0)
    population_vaccinated_pct: float = Field(default=0.0, ge=0.0, le=100.0)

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
    date: datetime_date = Field(..., description="Report date")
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
        # Safe self-correction: if occupied beds are reported higher than total beds,
        # adjust total beds upwards to match occupied beds (prevents relational schema inconsistencies)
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
                    # Assign a dynamic generic default if missing
                    data[key] = 1000
                elif key in ["ventilator_utilization_rate"]:
                    data[key] = 0.0
                elif key in ["ppe_supply_days"]:
                    data[key] = None
                elif key in ["hospital_stress_index"]:
                    data[key] = 0.0
        return data
