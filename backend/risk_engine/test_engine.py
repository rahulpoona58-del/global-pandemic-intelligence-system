import pytest
from backend.risk_engine.calculator import RiskCalculator

def test_cases_score_bounds_and_math():
    """Validates log-sigmoid casing boundaries and safe outputs."""
    # Under flat cases, score should be zero
    assert RiskCalculator.calculate_cases_score(0, 1000000) == 0.0
    assert RiskCalculator.calculate_cases_score(10, 0) == 0.0

    # Low caseload scenario
    low_score = RiskCalculator.calculate_cases_score(100, 1000000) # 10 per 100k
    assert low_score < 10.0

    # High caseload scenario
    high_score = RiskCalculator.calculate_cases_score(10000, 1000000) # 1000 per 100k
    assert high_score > 90.0

    # Strict maximum boundary cap
    extreme_score = RiskCalculator.calculate_cases_score(1000000, 1000000)
    assert extreme_score == 100.0


def test_death_growth_score():
    """Validates velocity tracking limits of rising and falling death counts."""
    # flat daily death velocity reports standard 50 score
    assert RiskCalculator.calculate_death_growth_score(5, 5) == 50.0

    # Zero deaths returns 0 risk
    assert RiskCalculator.calculate_death_growth_score(0, 5) == 0.0

    # Rising deaths increases risk score
    rising_score = RiskCalculator.calculate_death_growth_score(10, 5) # +100% velocity
    assert rising_score == 100.0

    # Drastic rising cap checks
    extreme_rising = RiskCalculator.calculate_death_growth_score(100, 5)
    assert extreme_rising == 100.0

    # Falling deaths decreases risk score
    falling_score = RiskCalculator.calculate_death_growth_score(2, 5) # -60% velocity
    assert falling_score == 20.0


def test_icu_score_exponential_growth():
    """Validates ICU pressure curves."""
    assert RiskCalculator.calculate_icu_score(0, 100) == 0.0
    assert RiskCalculator.calculate_icu_score(50, 0) == 0.0

    # Half occupancy stress curves (exponential should map to around ~28 points)
    half_occupancy = RiskCalculator.calculate_icu_score(50, 100)
    assert 25.0 < half_occupancy < 30.0

    # High occupancy (90%) maps closer to 100 points
    high_occupancy = RiskCalculator.calculate_icu_score(90, 100)
    assert high_occupancy > 80.0


def test_composite_country_risk():
    """Validates weighted composite risk indexes and vaccine dampening factors."""
    # High outbreak scenario with zero vaccine mitigation
    high_threat_score = RiskCalculator.calculate_country_risk_score(
        active_cases=15000,
        population=1000000,
        daily_deaths=20,
        yesterday_deaths=10,
        vaccination_pct=0.0,
        occupied_icu=95,
        total_icu=100,
        hospital_stress_idx=95.0
    )
    assert high_threat_score > 80.0

    # Identical outbreak metrics but with 80% vaccination mitigation coverage
    mitigated_score = RiskCalculator.calculate_country_risk_score(
        active_cases=15000,
        population=1000000,
        daily_deaths=20,
        yesterday_deaths=10,
        vaccination_pct=80.0,
        occupied_icu=95,
        total_icu=100,
        hospital_stress_idx=95.0
    )
    # Risk score must be lower by exactly 12 points (80 * 0.15)
    assert round(high_threat_score - mitigated_score, 2) == 12.0

    # System absolute boundary check (must never go below 5.0 baseline)
    clearance_score = RiskCalculator.calculate_country_risk_score(
        active_cases=0,
        population=1000000,
        daily_deaths=0,
        yesterday_deaths=0,
        vaccination_pct=100.0,
        occupied_icu=0,
        total_icu=100,
        hospital_stress_idx=0.0
    )
    assert clearance_score == 5.0
