import uuid
import sys
import os
from datetime import date, datetime, timedelta, timezone
from typing import Dict, List, Optional

# Ensure project path is accessible
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from sqlalchemy.orm import Session
from backend.database.session import SessionLocal, engine
from backend.database.models import (
    Base, User, Country, PandemicMetric, VaccinationMetric,
    HealthcareCapacity, Forecast, Alert, Mutation, RiskAssessment
)
from backend.auth.security import get_password_hash


def hash_password(password: str) -> str:
    """Generates a bcrypt-compatible hashed password using the auth security helper."""
    return get_password_hash(password)

# Initial countries dataset with geocodes
INITIAL_COUNTRIES = [
    {"code": "USA", "name": "United States", "latitude": 37.0902, "longitude": -95.7129, "population": 331000000, "region": "Americas"},
    {"code": "IND", "name": "India", "latitude": 20.5937, "longitude": 78.9629, "population": 1380000000, "region": "South-East Asia"},
    {"code": "GBR", "name": "United Kingdom", "latitude": 55.3781, "longitude": -3.4360, "population": 67000000, "region": "Europe"},
    {"code": "DEU", "name": "Germany", "latitude": 51.1657, "longitude": 10.4515, "population": 83000000, "region": "Europe"},
    {"code": "CHN", "name": "China", "latitude": 35.8617, "longitude": 104.1954, "population": 1400000000, "region": "Western Pacific"},
    {"code": "BRA", "name": "Brazil", "latitude": -14.2350, "longitude": -51.9253, "population": 212000000, "region": "Americas"},
    {"code": "JPN", "name": "Japan", "latitude": 36.2048, "longitude": 138.2529, "population": 126000000, "region": "Western Pacific"},
    {"code": "AUS", "name": "Australia", "latitude": -25.2744, "longitude": 133.7751, "population": 25000000, "region": "Western Pacific"},
]

def _load_env_operator_accounts() -> List[Dict[str, str]]:
    """
    Loads operator accounts strictly from environment variables so no plaintext
    credentials or personal emails are hardcoded in repository source code.
    """
    env_mode = os.getenv("ENVIRONMENT", "development").strip().lower()
    is_prod = env_mode in {"production", "prod"}

    specs = [
        ("SEED_ADMIN_EMAIL", "SEED_ADMIN_PASSWORD", None if is_prod else "ops-admin@who.int", "WHO Chief Operations Director", "administrator"),
        ("SEED_ANALYST_EMAIL", "SEED_ANALYST_PASSWORD", None if is_prod else "ops-analyst@who.int", "Lead EOC Telemetry Analyst", "analyst"),
        ("SEED_RESEARCHER_EMAIL", "SEED_RESEARCHER_PASSWORD", None if is_prod else "ops-researcher@who.int", "WHO Pathogen Researcher", "researcher"),
    ]
    accounts: List[Dict[str, str]] = []
    for email_var, pass_var, default_email, name, role in specs:
        email = (os.getenv(email_var) or default_email or "").strip().lower()
        password = os.getenv(pass_var) or ""
        if email and password:
            accounts.append({"email": email, "password": password, "name": name, "role": role})
    return accounts


def seed_database(
    db: Session,
    force_reset: bool = False,
    operator_accounts: Optional[List[Dict[str, str]]] = None,
) -> None:
    print("[+] Seeding Operations User registry...")
    users_to_seed = operator_accounts if operator_accounts is not None else _load_env_operator_accounts()
    if not users_to_seed:
        print("    - No SEED_*_PASSWORD environment variables configured; skipping operator account creation.")

    for u_data in users_to_seed:
        email = u_data["email"].strip().lower()
        existing_user = db.query(User).filter(User.email == email).first()
        if not existing_user:
            user_obj = User(
                id=uuid.uuid4(),
                email=email,
                hashed_password=hash_password(u_data["password"]),
                full_name=u_data["name"],
                role=u_data["role"],
                is_active=True,
            )
            db.add(user_obj)
            print(f"    - Created operator ({u_data['role']}): {email}")
        else:
            if force_reset or not existing_user.hashed_password.startswith(("$2a$", "$2b$", "$2y$", "sha256:")):
                existing_user.hashed_password = hash_password(u_data["password"])
                print(f"    - Updated operator credentials hash ({u_data['role']}): {email}")
            else:
                print(f"    - Operator already seeded: {email}")

    print("[+] Seeding Countries registry...")
    country_map = {}
    for c_data in INITIAL_COUNTRIES:
        existing_country = db.query(Country).filter(Country.code == c_data["code"]).first()
        if not existing_country:
            country = Country(
                id=uuid.uuid4(),
                code=c_data["code"],
                name=c_data["name"],
                latitude=c_data["latitude"],
                longitude=c_data["longitude"],
                population=c_data["population"],
                region=c_data["region"]
            )
            db.add(country)
            country_map[c_data["code"]] = country
        else:
            country_map[c_data["code"]] = existing_country
    db.commit()

    # Dates configurations (30-day timeline)
    today = date(2026, 5, 30)
    start_date = today - timedelta(days=30)
    print(f"[+] Seeding historical telemetry from {start_date} to {today}...")

    # Base values for modeling dynamic progression per country
    curves = {
        "USA": {"cases_init": 120000, "growth": 1.015, "icu_beds": 95000, "vax_init_pct": 68.2},
        "IND": {"cases_init": 85000, "growth": 1.022, "icu_beds": 120000, "vax_init_pct": 62.5},
        "GBR": {"cases_init": 18000, "growth": 1.008, "icu_beds": 12000, "vax_init_pct": 75.1},
        "DEU": {"cases_init": 22000, "growth": 1.011, "icu_beds": 28000, "vax_init_pct": 74.5},
        "CHN": {"cases_init": 180000, "growth": 1.015, "icu_beds": 150000, "vax_init_pct": 82.5},
        "BRA": {"cases_init": 45000, "growth": 1.025, "icu_beds": 42000, "vax_init_pct": 72.8},
        "JPN": {"cases_init": 12000, "growth": 1.005, "icu_beds": 18000, "vax_init_pct": 78.4},
        "AUS": {"cases_init": 1500, "growth": 0.992, "icu_beds": 4500, "vax_init_pct": 81.2},
    }

    # Preserve existing production/telemetry records unless force_reset is explicitly requested
    has_existing_metrics = db.query(PandemicMetric).first() is not None
    if has_existing_metrics and not force_reset:
        db.commit()
        print("[+] Existing telemetry metrics detected; skipping destructive seed overwrite.")
        return

    # Clean existing details only when explicitly resetting or empty
    db.query(PandemicMetric).delete()
    db.query(VaccinationMetric).delete()
    db.query(HealthcareCapacity).delete()
    db.query(RiskAssessment).delete()
    db.query(Alert).delete()
    db.query(Mutation).delete()
    db.query(Forecast).delete()
    db.commit()

    for code, country in country_map.items():
        curve = curves[code]
        cum_cases = int(curve["cases_init"] * 12)
        cum_deaths = int(cum_cases * 0.015)
        active_cases = curve["cases_init"]

        # Loop daily timeline
        for d in range(31):
            curr_date = start_date + timedelta(days=d)
            
            # 1. Pandemic Metrics
            daily_new_cases = int(active_cases * (curve["growth"] - 1.0 + (0.01 if d % 4 == 0 else -0.005)))
            if daily_new_cases < 0:
                daily_new_cases = 10
            daily_new_deaths = int(daily_new_cases * 0.012)
            
            active_cases = int(active_cases + daily_new_cases - (daily_new_cases * 0.92))  # recovery rate
            cum_cases += daily_new_cases
            cum_deaths += daily_new_deaths
            recovered = int(active_cases * 0.90)

            # Determine threat level classification
            stress_level = active_cases / country.population
            if stress_level > 0.0015:
                threat = "CRITICAL"
            elif stress_level > 0.0008:
                threat = "HIGH"
            elif stress_level > 0.0003:
                threat = "ELEVATED"
            else:
                threat = "LOW"

            p_metric = PandemicMetric(
                id=uuid.uuid4(),
                country_id=country.id,
                date=curr_date,
                active_cases=active_cases,
                cumulative_cases=cum_cases,
                cumulative_deaths=cum_deaths,
                daily_new_cases=daily_new_cases,
                daily_new_deaths=daily_new_deaths,
                recovered_cases=recovered,
                transmission_rate=round(curve["growth"] + (0.1 if d % 7 == 0 else -0.08), 2),
                threat_level=threat
            )
            db.add(p_metric)

            # 2. Vaccination Metrics
            vax_pct = min(95.0, curve["vax_init_pct"] + (d * 0.2))
            total_doses = int(country.population * (vax_pct / 100.0) * 1.8)
            people_vax = int(country.population * (vax_pct / 100.0))
            people_full = int(people_vax * 0.88)
            herd_immunity_date = today + timedelta(days=int((85.0 - vax_pct) / 0.2)) if vax_pct < 85.0 else None

            vax_metric = VaccinationMetric(
                id=uuid.uuid4(),
                country_id=country.id,
                date=curr_date,
                doses_administered=total_doses,
                people_vaccinated=people_vax,
                people_fully_vaccinated=people_full,
                population_vaccinated_pct=round(vax_pct, 2),
                projected_herd_immunity_date=herd_immunity_date
            )
            db.add(vax_metric)

            # 3. Healthcare Capacity
            total_beds = curve["icu_beds"]
            occupied_ratio = min(0.98, 0.45 + (active_cases / (total_beds * 1.2)))
            occupied_beds = int(total_beds * occupied_ratio)
            ventilator_ratio = min(0.95, occupied_ratio * 0.8)
            ppe_days = max(5, int(90 - (occupied_ratio * 70)))
            workers_infected = int(active_cases * 0.004)
            
            # Hospital Stress Index: composite of ICU occupancy, ventilator usage, and PPE shortages
            stress_idx = round((occupied_ratio * 50) + (ventilator_ratio * 30) + ((1.0 - (ppe_days/90.0)) * 20), 2)

            hc_metric = HealthcareCapacity(
                id=uuid.uuid4(),
                country_id=country.id,
                date=curr_date,
                total_icu_beds=total_beds,
                occupied_icu_beds=occupied_beds,
                ventilator_utilization_rate=round(ventilator_ratio, 2),
                ppe_supply_days=ppe_days,
                healthcare_workers_infected=workers_infected,
                hospital_stress_index=stress_idx
            )
            db.add(hc_metric)

            # 4. Risk Assessment
            overall_risk = round((stress_idx * 0.4) + ((active_cases / country.population) * 10000 * 0.4) + (vax_pct * -0.2 + 20), 2)
            overall_risk = max(5.0, min(98.0, overall_risk))
            travel_risk = max(5.0, min(95.0, overall_risk * 1.1 if threat in ["HIGH", "CRITICAL"] else overall_risk * 0.8))
            
            risk_metric = RiskAssessment(
                id=uuid.uuid4(),
                country_id=country.id,
                date=curr_date,
                overall_risk_score=overall_risk,
                travel_risk_score=travel_risk,
                healthcare_strain_score=stress_idx,
                transmission_index=round(1.0 + (overall_risk / 30.0), 2)
            )
            db.add(risk_metric)

        # 5. Seed Future Forecasts (from today out 7, 14, 30 days)
        forecast_horizons = [7, 14, 30]
        for horizon in forecast_horizons:
            target_date = today + timedelta(days=horizon)
            factor = (1.012 ** horizon) if code in ["USA", "IND", "BRA", "CHN"] else (0.995 ** horizon)
            predicted = int(active_cases * factor)
            lower_ci = int(predicted * 0.85)
            upper_ci = int(predicted * 1.20)
            
            model = "LSTM-Neural" if horizon <= 14 else "Prophet-Ensemble"
            explanation = f"Model predicts {'stable stabilization' if factor <= 1.0 else 'exponential compound expansion'} driven by R-coefficient variations, active vaccine coverage ({vax_pct}%), and hospital stress levels."

            forecast = Forecast(
                id=uuid.uuid4(),
                country_id=country.id,
                forecast_date=today,
                target_date=target_date,
                predicted_cases=predicted,
                predicted_deaths=int(predicted * 0.012),
                confidence_interval_lower=lower_ci,
                confidence_interval_upper=upper_ci,
                model_name=model,
                trend_explanation=explanation
            )
            db.add(forecast)

    # 6. Seed Mutations
    print("[+] Seeding pathogen genomic mutations...")
    mutations_data = [
        {"code": "CHN", "variant": "Omicron-Tactical", "lineage": "BA.6.12", "date_det": date(2026, 2, 10), "trans_inc": 65.0, "immune": 0.85, "sev": 0.75},
        {"code": "IND", "variant": "Delta-Cyber", "lineage": "B.1.617.2-C", "date_det": date(2025, 11, 5), "trans_inc": 80.0, "immune": 0.55, "sev": 1.45},
        {"code": "BRA", "variant": "Gamma-Amazonas", "lineage": "P.1.8", "date_det": date(2026, 1, 15), "trans_inc": 40.0, "immune": 0.60, "sev": 1.20},
    ]
    for mut in mutations_data:
        c_obj = country_map[mut["code"]]
        mutation = Mutation(
            id=uuid.uuid4(),
            country_id=c_obj.id,
            variant_name=mut["variant"],
            lineage=mut["lineage"],
            first_detected_date=mut["date_det"],
            transmission_increase_pct=mut["trans_inc"],
            immune_evasion_score=mut["immune"],
            severity_multiplier=mut["sev"]
        )
        db.add(mutation)

    # 7. Seed Operational Alert Center
    print("[+] Seeding Command Center Active Alerts...")
    alerts_data = [
        {
            "code": "BRA",
            "type": "CAPACITY",
            "severity": "CRITICAL",
            "title": "Rio de Janeiro ICU Saturation Threshold Exceeded",
            "msg": "Public and private sector ICU utilization rates have reached 98.4%. Ventilator stocks depleted. Emergency transfer pipelines activated."
        },
        {
            "code": "CHN",
            "type": "MUTATION",
            "severity": "WARNING",
            "title": "Variant Lineage BA.6.12 Detected",
            "msg": "Genomic sequencing reports a 65% increase in transmission rates. Notable antibody neutralization escape identified in Hubei province samples."
        },
        {
            "code": "IND",
            "type": "HOTSPOT",
            "severity": "WARNING",
            "title": "Sub-national Transmission Surge",
            "msg": "Daily incident rates in Maharashtra state show a +34.5% delta deviation from Prophet forecasts. Mobile testing response fleets dispatched."
        },
        {
            "code": None, # Global Alert
            "type": "SHORTAGE",
            "severity": "CRITICAL",
            "title": "Global Logistics Disruption: PPE Gear Supplies",
            "msg": "Freight transport corridors reporting severe throughput backlogs. WHO supply reserves distributed to prioritized regional warehouses."
        }
    ]
    for al in alerts_data:
        c_id = country_map[al["code"]].id if al["code"] is not None else None
        alert = Alert(
            id=uuid.uuid4(),
            country_id=c_id,
            type=al["type"],
            severity=al["severity"],
            title=al["title"],
            message=al["msg"],
            timestamp=datetime.now(timezone.utc) - timedelta(hours=2),
            is_resolved=False
        )
        db.add(alert)

    db.commit()
    print("[+] Database successfully seeded with 30-day realistic pandemic intelligence telemetry.")

if __name__ == "__main__":
    # Ensure tables are created in the database first (essential for SQLite fallback)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()

