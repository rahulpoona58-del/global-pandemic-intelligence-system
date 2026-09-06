from typing import Dict, Any, List
from datetime import date, timedelta
import math
import json

class SimulationEngineService:
    """
    Pandemic Digital Twin simulation model.
    Models population compartment values under varying transmission rates and coverages.
    Output is strictly labelled as: SCENARIO MODEL
    """
    @classmethod
    def run_scenario(
        cls,
        population: int,
        infection_rate: float,  # Beta: contact rate * transmission probability
        recovery_rate: float,   # Gamma: 1 / duration of infection (e.g. 0.1 for 10 days)
        vaccination_coverage: float,  # 0.0 to 100.0 (reduces susceptible population)
        intervention_level: float,    # 0.0 to 1.0 (reduces transmission rate)
        healthcare_capacity: float,   # Available ICU beds
        duration_days: int = 90
    ) -> Dict[str, Any]:
        """
        Runs a compartmental SIR simulation loop over duration_days.
        Returns:
        - projected_cases: list of dicts (day, active_cases)
        - projected_hospital_demand: list of dicts (day, bed_occupancy)
        - projected_deaths: int
        - peak_date: date
        - healthcare_overload_probability: float
        - scenario_assumptions: str
        """
        # Apply vaccine efficacy discount to starting susceptible population
        vaccinated = (vaccination_coverage / 100.0) * population
        susceptible = float(population - (vaccinated * 0.9)) # Assume 90% vaccine efficacy
        
        # Apply intervention mitigation on transmission rate
        effective_beta = infection_rate * (1.0 - (intervention_level * 0.7)) # Cap intervention effect
        gamma = recovery_rate if recovery_rate > 0 else 0.1
        
        # Initial compartments
        infected = 100.0 # Start with 100 active cases
        recovered = float(vaccinated * 0.9)
        
        projected_cases = []
        projected_hospital_demand = []
        
        peak_cases = 0.0
        peak_day = 0
        total_deaths = 0.0
        overload_days = 0
        
        # Run step iteration
        for t in range(duration_days):
            # SIR differential steps approximation
            new_infections = (effective_beta * susceptible * infected) / population
            new_recoveries = gamma * infected
            
            susceptible = max(0.0, susceptible - new_infections)
            infected = max(0.0, infected + new_infections - new_recoveries)
            recovered = min(float(population), recovered + new_recoveries)
            
            # Hospital demand is estimated as 5% of active infections
            demand = infected * 0.05
            
            # Mortality is modeled as 1% of recoveries, increasing if hospitals overload
            death_factor = 0.01
            if demand > healthcare_capacity:
                overload_days += 1
                death_factor = 0.02 # Double mortality rate due to triage/overload
            
            total_deaths += new_recoveries * death_factor
            
            projected_cases.append({"day": t, "active_cases": int(infected)})
            projected_hospital_demand.append({"day": t, "bed_occupancy": int(demand)})
            
            if infected > peak_cases:
                peak_cases = infected
                peak_day = t
                
        # Calculate peak date
        start_date = date.today()
        peak_date_calc = start_date + timedelta(days=peak_day)
        
        # Calculate overload probability based on percentage of days overloaded
        overload_probability = float(overload_days) / duration_days
        
        risk_level = "LOW"
        if overload_probability > 0.5:
            risk_level = "CRITICAL"
        elif overload_probability > 0.2 or peak_cases > (population * 0.05):
            risk_level = "HIGH"
        elif peak_cases > (population * 0.01):
            risk_level = "MEDIUM"
            
        assumptions = (
            f"SCENARIO MODEL: Simulated under {vaccination_coverage}% vaccination, "
            f"{intervention_level * 100}% intervention density, and {healthcare_capacity} beds capacity."
        )

        return {
            "projected_cases": projected_cases,
            "projected_hospital_demand": projected_hospital_demand,
            "projected_deaths": int(total_deaths),
            "peak_date": peak_date_calc,
            "healthcare_overload_probability": round(overload_probability, 4),
            "risk_level": risk_level,
            "scenario_assumptions": assumptions
        }
