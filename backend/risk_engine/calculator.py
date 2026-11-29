import math
import logging

logger = logging.getLogger("RiskCalculator")

class RiskCalculator:
    """
    Mathematical assessment formula engine for evaluating pandemic threat vectors.
    """
    @staticmethod
    def calculate_cases_score(active_cases: int, population: int) -> float:
        """
        Evaluates active cases per 100k citizens.
        Normalizes to 0-100 scale using logarithmic sigmoid saturation.
        """
        if population <= 0 or active_cases <= 0:
            return 0.0
        
        cases_per_100k = (active_cases / population) * 100000.0
        # A cases_per_100k of 500 or more represents high threat (sigmoid midpoint at 250)
        score = 100.0 / (1.0 + math.exp(-0.015 * (cases_per_100k - 250.0)))
        return round(max(0.0, min(100.0, score)), 2)

    @staticmethod
    def calculate_death_growth_score(daily_deaths: int, yesterday_deaths: int) -> float:
        """
        Evaluates velocity and direction of death metrics.
        An increasing death count multiplies risk factors.
        """
        if daily_deaths <= 0:
            return 0.0
        
        if yesterday_deaths <= 0:
            # Baseline entry if starting from zero deaths
            return 50.0
        
        # Calculate percentage velocity delta
        change_ratio = (daily_deaths - yesterday_deaths) / yesterday_deaths
        # Scale to 0-100 index (a 100% increase translates to 100 points, flat is 50 points)
        score = 50.0 + (change_ratio * 50.0)
        return round(max(0.0, min(100.0, score)), 2)

    @staticmethod
    def calculate_icu_score(occupied_beds: int, total_beds: int) -> float:
        """
        Evaluates clinical intensive care unit bed occupancies.
        Risk escalates exponentially as capacity limits are breached.
        """
        if total_beds <= 0 or occupied_beds <= 0:
            return 0.0
        
        occupancy_ratio = occupied_beds / total_beds
        # Exponential curve so that stress rises slowly at low values but skyrockets past 80% occupancy
        score = 100.0 * (occupancy_ratio ** 1.8)
        return round(max(0.0, min(100.0, score)), 2)

    @classmethod
    def calculate_country_risk_score(
        cls,
        active_cases: int,
        population: int,
        daily_deaths: int,
        yesterday_deaths: int,
        vaccination_pct: float,
        occupied_icu: int,
        total_icu: int,
        hospital_stress_idx: float
    ) -> float:
        """
        Calculates the composite Country Risk Score.
        Combines active caseload (25%), death velocity (20%), ICU occupancy (25%),
        hospital stress (15%), and vaccination mitigation indexes (-15%).
        """
        cases_score = cls.calculate_cases_score(active_cases, population)
        death_score = cls.calculate_death_growth_score(daily_deaths, yesterday_deaths)
        icu_score = cls.calculate_icu_score(occupied_icu, total_icu)
        
        # Scale mitigation based on vaccination metrics (dampens overall risk index)
        # However, vaccination alone cannot nullify extreme clinical active outbreaks
        vax_mitigation = vaccination_pct * 0.15

        raw_score = (
            (0.25 * cases_score) +
            (0.20 * death_score) +
            (0.25 * icu_score) +
            (0.15 * hospital_stress_idx) -
            vax_mitigation
        )
        
        # Enforce boundary limits (5.0 minimum baseline monitoring, 100.0 max)
        composite_score = round(max(5.0, min(100.0, raw_score)), 2)
        return composite_score

    @staticmethod
    def calculate_travel_risk_score(overall_risk: float, transmission_rate: float | None) -> float:
        """
        Evaluates travel threat indexes.
        Derived from composite risk levels, scale-multiplied by local Rt values.
        """
        rt = transmission_rate if transmission_rate is not None else 1.0
        # If Rt is elevated, border control vectors must rise
        multiplier = 1.0 + max(0.0, (rt - 1.0) * 0.3)
        score = overall_risk * multiplier
        return round(max(5.0, min(100.0, score)), 2)

    @staticmethod
    def calculate_transmission_index(transmission_rate: float | None, active_cases: int, population: int) -> float:
        """
        Calculates the local transmission index coefficient between 0.0 and 5.0.
        Composite of current Rt rate and active population caseload density.
        """
        rt = transmission_rate if transmission_rate is not None else 1.0
        caseload_density = active_cases / population if population > 0 else 0.0
        # Scale coefficient slightly upwards for dense outbreak zones
        index = rt * (1.0 + (caseload_density * 1000.0))
        return round(max(0.0, min(5.0, index)), 2)

    @classmethod
    def explain_country_risk_score(
        cls,
        *,
        active_cases: int,
        population: int,
        daily_deaths: int,
        yesterday_deaths: int,
        vaccination_pct: float,
        occupied_icu: int,
        total_icu: int,
        hospital_stress_idx: float,
        transmission_rate: float | None = None,
        has_healthcare_observation: bool = True,
        has_vaccination_observation: bool = True,
    ) -> dict:
        """
        Returns full transparent mathematical factor attribution explaining exactly how the
        composite risk score is computed and flagging observed vs defaulted inputs.
        """
        cases_score = cls.calculate_cases_score(active_cases, population)
        death_score = cls.calculate_death_growth_score(daily_deaths, yesterday_deaths)
        icu_score = cls.calculate_icu_score(occupied_icu, total_icu)
        vax_mitigation = round(vaccination_pct * 0.15, 2)

        weighted_cases = round(0.25 * cases_score, 2)
        weighted_deaths = round(0.20 * death_score, 2)
        weighted_icu = round(0.25 * icu_score, 2)
        weighted_stress = round(0.15 * hospital_stress_idx, 2)
        raw_sum = round(
            weighted_cases + weighted_deaths + weighted_icu + weighted_stress - vax_mitigation,
            2,
        )
        composite = round(max(5.0, min(100.0, raw_sum)), 2)
        travel_risk = cls.calculate_travel_risk_score(composite, transmission_rate)
        transmission_idx = cls.calculate_transmission_index(transmission_rate, active_cases, population)

        return {
            "composite_risk_score": composite,
            "raw_unclamped_score": raw_sum,
            "minimum_floor": 5.0,
            "maximum_cap": 100.0,
            "travel_risk_score": travel_risk,
            "transmission_index": transmission_idx,
            "formula": (
                "clamp(0.25*cases_score + 0.20*death_velocity_score + 0.25*icu_score "
                "+ 0.15*hospital_stress_index - 0.15*vaccination_pct, 5.0, 100.0)"
            ),
            "factors": [
                {
                    "factor": "active_caseload_density",
                    "weight": 0.25,
                    "raw_value": {
                        "active_cases": active_cases,
                        "cases_per_100k": round((active_cases / population) * 100000.0, 2) if population > 0 else 0.0,
                    },
                    "sub_score": cases_score,
                    "weighted_contribution": weighted_cases,
                    "data_origin": "OBSERVED",
                    "description": "Logistic sigmoid saturation over active cases per 100k population (midpoint 250/100k).",
                },
                {
                    "factor": "mortality_velocity",
                    "weight": 0.20,
                    "raw_value": {"daily_deaths": daily_deaths, "yesterday_deaths": yesterday_deaths},
                    "sub_score": death_score,
                    "weighted_contribution": weighted_deaths,
                    "data_origin": "OBSERVED",
                    "description": "Day-over-day death growth velocity scaled around flat baseline = 50.",
                },
                {
                    "factor": "icu_bed_pressure",
                    "weight": 0.25,
                    "raw_value": {
                        "occupied_icu_beds": occupied_icu,
                        "total_icu_beds": total_icu,
                        "occupancy_pct": round((occupied_icu / total_icu) * 100.0, 2) if total_icu > 0 else 0.0,
                    },
                    "sub_score": icu_score,
                    "weighted_contribution": weighted_icu,
                    "data_origin": "OBSERVED" if has_healthcare_observation else "DEFAULT_MISSING",
                    "description": "Nonlinear exponential ICU saturation curve: 100 * (occupied / total)^1.8.",
                },
                {
                    "factor": "hospital_stress_index",
                    "weight": 0.15,
                    "raw_value": hospital_stress_idx,
                    "sub_score": round(hospital_stress_idx, 2),
                    "weighted_contribution": weighted_stress,
                    "data_origin": "OBSERVED" if has_healthcare_observation else "DEFAULT_MISSING",
                    "description": "Reported clinical system strain index (0-100).",
                },
                {
                    "factor": "immunization_mitigation",
                    "weight": -0.15,
                    "raw_value": {"vaccination_pct": vaccination_pct},
                    "sub_score": round(vaccination_pct, 2),
                    "weighted_contribution": -vax_mitigation,
                    "data_origin": "OBSERVED" if has_vaccination_observation else "DEFAULT_MISSING",
                    "description": "Protective immunity offset reducing composite risk up to -15 points at 100% coverage.",
                },
            ],
        }
