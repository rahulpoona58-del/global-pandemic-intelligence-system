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
