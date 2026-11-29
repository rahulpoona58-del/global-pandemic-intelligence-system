from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload
from pydantic import BaseModel, ConfigDict, Field
from typing import List, Optional, Dict, Any
import uuid
from datetime import date, datetime, timezone
import json

from backend.auth.deps import get_current_user
from backend.database.session import get_db
from backend.database.models import (
    DiseaseEvent, IntelligenceSource, Claim, EvidenceLink,
    SimulationRun, Investigation, NewsReport, VerificationResult,
    Mutation, HealthcareCapacity, VaccinationMetric, User
)
from backend.services.simulation_engine import SimulationEngineService
from backend.services.risk_fusion import RiskFusionService
from backend.services.pipeline_orchestrator import PipelineOrchestratorService

router = APIRouter(prefix="/api", tags=["EOC Intelligence Integration"])

# --- PYDANTIC SCHEMAS ---

class DiseaseEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    disease: str
    pathogen: str
    country_code: str
    location: str
    current_cases: int
    growth_rate: float
    deaths: int
    transmission_indicators: str
    geographic_spread: str
    healthcare_pressure: str
    vaccination_coverage: float
    mutation_activity: str
    evidence_confidence: float


class IntelligenceSourceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    source_type: str
    url: Optional[str]
    reliability_score: float
    is_active: bool


class SimulationRequest(BaseModel):
    population: int = Field(1000000, gt=0, description="Base population")
    infection_rate: float = Field(0.2, ge=0.0, le=5.0, description="Transmission rate")
    recovery_rate: float = Field(0.1, gt=0.0, le=1.0, description="Recovery rate")
    vaccination_coverage: float = Field(70.0, ge=0.0, le=100.0, description="Percent vaccinated")
    intervention_level: float = Field(0.5, ge=0.0, le=1.0, description="Intervention mitigation factor")
    healthcare_capacity: float = Field(5000.0, gt=0.0, description="Hospital beds count")
    duration_days: int = Field(90, ge=1, le=365, description="Duration in days")


class EventSimulationRequest(BaseModel):
    duration_days: int = Field(90, ge=1, le=365, description="Simulation duration in days")
    transmission_rate: float = Field(0.2, ge=0.0, le=5.0, description="Transmission multiplier")
    vaccination_coverage: float = Field(70.0, ge=0.0, le=100.0, description="Vaccine coverage percent")
    intervention_level: float = Field(0.5, ge=0.0, le=1.0, description="Mitigation coefficient")
    healthcare_capacity: float = Field(5000.0, gt=0.0, description="ICU beds capacity")


class SimulationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    event_id: Optional[uuid.UUID]
    duration_days: int
    transmission_rate: float
    vaccination_coverage: float
    intervention_level: float
    healthcare_capacity: float
    projected_cases: List[Dict[str, Any]]
    projected_hospital_demand: List[Dict[str, Any]]
    projected_deaths: int
    peak_date: date
    healthcare_overload_probability: float
    scenario_assumptions: str
    simulated_at: datetime


class InvestigationRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    disease: Optional[str] = None
    country_code: Optional[str] = Field(None, min_length=3, max_length=3)
    outbreak_id: Optional[uuid.UUID] = None
    variant: Optional[str] = None
    claim_id: Optional[uuid.UUID] = None
    notes: Optional[str] = None


class InvestigationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    disease: Optional[str]
    country_code: Optional[str]
    outbreak_id: Optional[uuid.UUID]
    variant: Optional[str]
    claim_id: Optional[uuid.UUID]
    notes: Optional[str]
    created_at: datetime

class TimelineEvent(BaseModel):
    event_type: str  # NEWS, OFFICIAL, EVIDENCE, VERIFICATION, MUTATION, HEALTHCARE, VACCINATION, SIMULATION
    timestamp: datetime
    title: str
    description: str
    metadata: Dict[str, Any]

# --- ENDPOINTS ---

@router.get("/intelligence/events", response_model=List[DiseaseEventResponse])
def get_disease_events(
    skip: int = Query(0, ge=0, description="Pagination offset"),
    limit: int = Query(100, ge=1, le=500, description="Maximum disease events to return"),
    db: Session = Depends(get_db),
):
    """Retrieves registered active disease events with pagination."""
    return db.query(DiseaseEvent).order_by(DiseaseEvent.created_at.desc()).offset(skip).limit(limit).all()

@router.get("/intelligence/sources", response_model=List[IntelligenceSourceResponse])
def get_intelligence_sources(
    skip: int = Query(0, ge=0, description="Pagination offset"),
    limit: int = Query(100, ge=1, le=500, description="Maximum sources to return"),
    db: Session = Depends(get_db),
):
    """Retrieves monitored intelligence source registries with pagination."""
    return db.query(IntelligenceSource).order_by(IntelligenceSource.reliability_score.desc()).offset(skip).limit(limit).all()

@router.get("/evidence/{disease}", response_model=Dict[str, Any])
def get_evidence_graph_by_disease(disease: str, db: Session = Depends(get_db)):
    """
    Returns the evidence graph for a disease, connecting claims, sources, evidence, and results.
    """
    claims = (
        db.query(Claim)
        .options(joinedload(Claim.evidence_links).joinedload(EvidenceLink.source))
        .join(Claim.disease_event)
        .filter(DiseaseEvent.disease.ilike(f"%{disease}%"))
        .all()
    )

    nodes = []
    edges = []

    # Map disease as central node
    disease_node_id = f"disease:{disease}"
    nodes.append({
        "id": disease_node_id,
        "type": "DISEASE",
        "label": disease,
        "properties": {}
    })

    for c in claims:
        claim_node_id = f"claim:{c.id}"
        nodes.append({
            "id": claim_node_id,
            "type": "CLAIM",
            "label": c.text[:40] + "...",
            "properties": {
                "text": c.text,
                "status": c.status,
                "confidence": c.confidence_score,
                "extracted_at": c.extracted_at.isoformat()
            }
        })
        # Edge from Claim to Disease
        edges.append({
            "source": claim_node_id,
            "target": disease_node_id,
            "type": "CONCERNS",
            "weight": c.confidence_score / 100.0
        })

        # Evidence links preloaded via joinedload
        for link in c.evidence_links:
            source_node_id = f"source:{link.source_id}"
            # Check if source node exists in list
            if not any(n["id"] == source_node_id for n in nodes):
                nodes.append({
                    "id": source_node_id,
                    "type": "SOURCE",
                    "label": link.source.name,
                    "properties": {
                        "name": link.source.name,
                        "type": link.source.source_type,
                        "reliability": link.source.reliability_score
                    }
                })
            
            # Edge from Source to Claim
            edges.append({
                "source": source_node_id,
                "target": claim_node_id,
                "type": link.relationship_type,
                "weight": link.confidence_weight / 100.0,
                "properties": {
                    "snippet": link.snippet,
                    "url": link.url
                }
            })

    return {
        "nodes": nodes,
        "edges": edges
    }

@router.post("/simulation/run", response_model=SimulationResponse)
def run_simulation(
    req: SimulationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Triggers a digital twin SEIR scenario simulation."""
    sim_data = SimulationEngineService.run_scenario(
        population=req.population,
        infection_rate=req.infection_rate,
        recovery_rate=req.recovery_rate,
        vaccination_coverage=req.vaccination_coverage,
        intervention_level=req.intervention_level,
        healthcare_capacity=req.healthcare_capacity,
        duration_days=req.duration_days
    )

    sim_run = SimulationRun(
        id=uuid.uuid4(),
        duration_days=req.duration_days,
        transmission_rate=req.infection_rate,
        vaccination_coverage=req.vaccination_coverage,
        intervention_level=req.intervention_level,
        healthcare_capacity=req.healthcare_capacity,
        projected_cases=json.dumps(sim_data["projected_cases"]),
        projected_hospital_demand=json.dumps(sim_data["projected_hospital_demand"]),
        projected_deaths=sim_data["projected_deaths"],
        peak_date=sim_data["peak_date"],
        healthcare_overload_probability=sim_data["healthcare_overload_probability"],
        scenario_assumptions=sim_data["scenario_assumptions"]
    )
    db.add(sim_run)
    db.commit()

    return SimulationResponse(
        id=sim_run.id,
        event_id=None,
        duration_days=sim_run.duration_days,
        transmission_rate=sim_run.transmission_rate,
        vaccination_coverage=sim_run.vaccination_coverage,
        intervention_level=sim_run.intervention_level,
        healthcare_capacity=sim_run.healthcare_capacity,
        projected_cases=sim_data["projected_cases"],
        projected_hospital_demand=sim_data["projected_hospital_demand"],
        projected_deaths=sim_run.projected_deaths,
        peak_date=sim_run.peak_date,
        healthcare_overload_probability=sim_run.healthcare_overload_probability,
        scenario_assumptions=sim_run.scenario_assumptions,
        simulated_at=sim_run.simulated_at
    )

@router.get("/simulation/{id}", response_model=SimulationResponse)
def get_simulation_run(id: uuid.UUID, db: Session = Depends(get_db)):
    """Retrieves digital twin simulation logs by run ID."""
    sim = db.query(SimulationRun).filter(SimulationRun.id == id).first()
    if not sim:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Simulation run with ID '{id}' not found."
        )
    return SimulationResponse(
        id=sim.id,
        event_id=sim.event_id,
        duration_days=sim.duration_days,
        transmission_rate=sim.transmission_rate,
        vaccination_coverage=sim.vaccination_coverage,
        intervention_level=sim.intervention_level,
        healthcare_capacity=sim.healthcare_capacity,
        projected_cases=json.loads(sim.projected_cases),
        projected_hospital_demand=json.loads(sim.projected_hospital_demand),
        projected_deaths=sim.projected_deaths,
        peak_date=sim.peak_date,
        healthcare_overload_probability=sim.healthcare_overload_probability,
        scenario_assumptions=sim.scenario_assumptions,
        simulated_at=sim.simulated_at
    )

@router.post("/intelligence/simulate/{event_id}", response_model=SimulationResponse)
def simulate_disease_event(
    event_id: uuid.UUID,
    req: EventSimulationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Converts a verified disease event into a digital twin simulation scenario."""
    event = db.query(DiseaseEvent).filter(DiseaseEvent.id == event_id).first()
    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Disease event ID '{event_id}' not found."
        )

    # Resolve country population
    from backend.database.models import Country
    country = db.query(Country).filter(Country.code == event.country_code).first()
    population = country.population if country else 1000000

    sim_data = SimulationEngineService.run_scenario(
        population=population,
        infection_rate=req.transmission_rate,
        recovery_rate=0.1,
        vaccination_coverage=req.vaccination_coverage,
        intervention_level=req.intervention_level,
        healthcare_capacity=req.healthcare_capacity,
        duration_days=req.duration_days
    )

    sim_run = SimulationRun(
        id=uuid.uuid4(),
        event_id=event.id,
        duration_days=req.duration_days,
        transmission_rate=req.transmission_rate,
        vaccination_coverage=req.vaccination_coverage,
        intervention_level=req.intervention_level,
        healthcare_capacity=req.healthcare_capacity,
        projected_cases=json.dumps(sim_data["projected_cases"]),
        projected_hospital_demand=json.dumps(sim_data["projected_hospital_demand"]),
        projected_deaths=sim_data["projected_deaths"],
        peak_date=sim_data["peak_date"],
        healthcare_overload_probability=sim_data["healthcare_overload_probability"],
        scenario_assumptions=sim_data["scenario_assumptions"]
    )
    db.add(sim_run)
    db.commit()

    return SimulationResponse(
        id=sim_run.id,
        event_id=sim_run.event_id,
        duration_days=sim_run.duration_days,
        transmission_rate=sim_run.transmission_rate,
        vaccination_coverage=sim_run.vaccination_coverage,
        intervention_level=sim_run.intervention_level,
        healthcare_capacity=sim_run.healthcare_capacity,
        projected_cases=sim_data["projected_cases"],
        projected_hospital_demand=sim_data["projected_hospital_demand"],
        projected_deaths=sim_run.projected_deaths,
        peak_date=sim_run.peak_date,
        healthcare_overload_probability=sim_run.healthcare_overload_probability,
        scenario_assumptions=sim_run.scenario_assumptions,
        simulated_at=sim_run.simulated_at
    )

@router.post("/investigations", response_model=InvestigationResponse)
def create_investigation(
    req: InvestigationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Creates a new analyst investigation ticket."""
    investigation = Investigation(
        id=uuid.uuid4(),
        title=req.title,
        disease=req.disease,
        country_code=req.country_code,
        outbreak_id=req.outbreak_id,
        variant=req.variant,
        claim_id=req.claim_id,
        notes=req.notes
    )
    db.add(investigation)
    db.commit()
    return investigation

@router.get("/investigations/{id}", response_model=Dict[str, Any])
def get_investigation_details(id: uuid.UUID, db: Session = Depends(get_db)):
    """Retrieves full nested audit trails of an investigation."""
    inv = db.query(Investigation).filter(Investigation.id == id).first()
    if not inv:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Investigation with ID '{id}' not found."
        )

    claims = []
    evidence = []
    verifications = []
    risks = []
    simulations = []

    c = None
    if inv.claim_id:
        c = (
            db.query(Claim)
            .options(joinedload(Claim.evidence_links).joinedload(EvidenceLink.source))
            .filter(Claim.id == inv.claim_id)
            .first()
        )
        if c:
            claims.append({
                "id": str(c.id),
                "text": c.text,
                "status": c.status,
                "confidence_score": c.confidence_score
            })
            verifications.append({
                "claim_id": str(c.id),
                "status": c.status,
                "confidence_score": c.confidence_score
            })
            for l in c.evidence_links:
                evidence.append({
                    "id": str(l.id),
                    "source_name": l.source.name,
                    "url": l.url,
                    "snippet": l.snippet,
                    "relationship": l.relationship_type
                })

    # Retrieve risk assessments matching the target country using persisted vaccination & mutation data
    if inv.country_code:
        from backend.database.models import Country, RiskAssessment
        country = db.query(Country).filter(Country.code == inv.country_code.upper()).first()
        if country:
            ra = (
                db.query(RiskAssessment)
                .filter(RiskAssessment.country_id == country.id)
                .order_by(RiskAssessment.date.desc())
                .first()
            )
            vax = (
                db.query(VaccinationMetric)
                .filter(VaccinationMetric.country_id == country.id)
                .order_by(VaccinationMetric.date.desc())
                .first()
            )
            mut_count = db.query(Mutation).filter(Mutation.country_id == country.id).count()
            if ra:
                fused = RiskFusionService.calculate_fused_risk({
                    "cases_growth_rate": ra.transmission_index,
                    "healthcare_pressure": "CRITICAL" if ra.healthcare_strain_score > 80 else ("MODERATE" if ra.healthcare_strain_score > 40 else "LOW"),
                    "vaccination_coverage": float(vax.population_vaccinated_pct) if vax else 0.0,
                    "mutation_activity": "HIGH" if mut_count > 0 else "STABLE",
                    "geographic_spread": "LOCALIZED",
                    "evidence_confidence": c.confidence_score if c else 80.0
                })
                risks.append(fused)

    # Retrieve simulations matching the disease event
    if inv.outbreak_id:
        sims = db.query(SimulationRun).filter(SimulationRun.event_id == inv.outbreak_id).all()
        for s in sims:
            simulations.append({
                "id": str(s.id),
                "deaths": s.projected_deaths,
                "peak_date": s.peak_date.isoformat(),
                "healthcare_overload_probability": s.healthcare_overload_probability,
                "scenario_assumptions": s.scenario_assumptions
            })

    return {
        "investigation_id": str(inv.id),
        "title": inv.title,
        "disease": inv.disease,
        "country_code": inv.country_code,
        "variant": inv.variant,
        "claims": claims,
        "evidence": evidence,
        "verifications": verifications,
        "risks": risks,
        "simulations": simulations
    }

@router.get("/intelligence/timeline/{disease}", response_model=List[TimelineEvent])
def get_disease_intelligence_timeline(
    disease: str,
    skip: int = Query(0, ge=0, description="Pagination offset"),
    limit: int = Query(100, ge=1, le=500, description="Maximum timeline events to return"),
    db: Session = Depends(get_db),
):
    """
    Returns a unified chronological timeline combining news reports, official bulletins,
    evidence validations, mutations sequencing, healthcare capacity metrics, and simulated events.
    """
    timeline: List[TimelineEvent] = []

    # 1. Ingested News Reports (eagerly load verification_result)
    reports = (
        db.query(NewsReport)
        .options(joinedload(NewsReport.verification_result))
        .filter(NewsReport.disease.ilike(f"%{disease}%"))
        .all()
    )
    for r in reports:
        timeline.append(TimelineEvent(
            event_type="NEWS",
            timestamp=r.publication_date,
            title=f"News Report: {r.title}",
            description=r.content[:150] + "...",
            metadata={"source": r.source, "url": r.url}
        ))

        # Check for verification results
        if r.verification_result:
            timeline.append(TimelineEvent(
                event_type="VERIFICATION",
                timestamp=r.verification_result.updated_at,
                title=f"Verification: {r.verification_result.status}",
                description=r.verification_result.reasoning,
                metadata={"confidence": r.verification_result.confidence_score}
            ))

    # 2. Genomic Mutations
    muts = db.query(Mutation).filter(Mutation.variant_name.ilike(f"%{disease}%") | Mutation.lineage.ilike(f"%{disease}%")).all()
    for m in muts:
        # Convert date to datetime at midnight UTC for timeline alignment
        dt = datetime.combine(m.first_detected_date, datetime.min.time(), tzinfo=timezone.utc) if hasattr(m.first_detected_date, "timetuple") else datetime.now(timezone.utc)
        timeline.append(TimelineEvent(
            event_type="MUTATION",
            timestamp=dt,
            title=f"Genomic sequencing: {m.lineage} ({m.variant_name})",
            description=f"Genomic mutation sequenced. Transmissibility increases by {m.transmission_increase_pct}%. Evasion: {m.immune_evasion_score}.",
            metadata={"severity_multiplier": m.severity_multiplier}
        ))

    # Sort chronologically newest first and apply pagination
    timeline.sort(key=lambda x: x.timestamp, reverse=True)
    return timeline[skip : skip + limit]
