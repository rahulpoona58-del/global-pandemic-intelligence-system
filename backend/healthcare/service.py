import uuid
from datetime import date
from sqlalchemy.orm import Session
from sqlalchemy import desc
from typing import List, Optional

from backend.database.models import Country, HealthcareCapacity

class HealthcareCapacityService:
    """
    Production-grade business logic layer for tracking ICU occupancy,
    ventilator demand, PPE reserve timelines, and medical workforce infections.
    """

    @staticmethod
    def get_latest_status(db: Session, country_code: str) -> Optional[HealthcareCapacity]:
        """
        Retrieves the most recent healthcare capacity telemetry record for a country.
        """
        country = db.query(Country).filter(Country.code == country_code.upper()).first()
        if not country:
            return None

        return db.query(HealthcareCapacity).filter(
            HealthcareCapacity.country_id == country.id
        ).order_by(
            desc(HealthcareCapacity.date)
        ).first()

    @staticmethod
    def get_history(db: Session, country_code: str, limit: int = 30) -> List[HealthcareCapacity]:
        """
        Retrieves chronological historical telemetry records for a country's clinical load.
        Used to feed live scrubber timelines and multi-day load projections.
        """
        country = db.query(Country).filter(Country.code == country_code.upper()).first()
        if not country:
            return []

        return db.query(HealthcareCapacity).filter(
            HealthcareCapacity.country_id == country.id
        ).order_by(
            HealthcareCapacity.date.asc()
        ).limit(limit).all()

    @staticmethod
    def get_global_status(db: Session, target_date: date) -> List[HealthcareCapacity]:
        """
        Retrieves capacity telemetry for all registered countries on a specific date.
        Enables cross-sector tracking in the main operational room.
        """
        return db.query(HealthcareCapacity).filter(
            HealthcareCapacity.date == target_date
        ).all()

    @staticmethod
    def update_capacity_metrics(
        db: Session,
        country_code: str,
        assessment_date: date,
        total_icu_beds: int,
        occupied_icu_beds: int,
        ventilator_utilization_rate: float,
        ppe_supply_days: Optional[int] = None,
        healthcare_workers_infected: int = 0
    ) -> HealthcareCapacity:
        """
        Creates or updates a daily capacity record and calculates the composite Hospital Stress Index.
        The stress index combines ICU occupancy stress (50%), ventilator usage (30%),
        and critical PPE depletion indicators (20%).
        """
        country = db.query(Country).filter(Country.code == country_code.upper()).first()
        if not country:
            raise ValueError(f"Country with ISO-3 code '{country_code}' not found.")

        # Calculate composite Hospital Stress Index (0.0 to 100.0)
        occupied_ratio = occupied_icu_beds / total_icu_beds if total_icu_beds > 0 else 0.0
        occupied_ratio = min(1.0, max(0.0, occupied_ratio))

        vent_ratio = min(1.0, max(0.0, ventilator_utilization_rate))

        # PPE shortage penalty (maximum 20 points for 0 days left, scaling down to 0 points at 90+ days)
        ppe_val = ppe_supply_days if ppe_supply_days is not None else 90
        ppe_penalty = (1.0 - min(90, max(0, ppe_val)) / 90.0)

        # Composite score
        stress_score = round(
            (occupied_ratio * 50.0) +
            (vent_ratio * 30.0) +
            (ppe_penalty * 20.0),
            2
        )

        # Check for existing record on this day
        record = db.query(HealthcareCapacity).filter(
            HealthcareCapacity.country_id == country.id,
            HealthcareCapacity.date == assessment_date
        ).first()

        if record:
            record.total_icu_beds = total_icu_beds
            record.occupied_icu_beds = occupied_icu_beds
            record.ventilator_utilization_rate = ventilator_utilization_rate
            record.ppe_supply_days = ppe_supply_days
            record.healthcare_workers_infected = healthcare_workers_infected
            record.hospital_stress_index = stress_score
        else:
            record = HealthcareCapacity(
                id=uuid.uuid4(),
                country_id=country.id,
                date=assessment_date,
                total_icu_beds=total_icu_beds,
                occupied_icu_beds=occupied_icu_beds,
                ventilator_utilization_rate=ventilator_utilization_rate,
                ppe_supply_days=ppe_supply_days,
                healthcare_workers_infected=healthcare_workers_infected,
                hospital_stress_index=stress_score
            )
            db.add(record)

        db.commit()
        db.refresh(record)
        return record
