# WHO Global Operations Emergency Center // Pandemic Intelligence System

A production-grade, tactical Command Operations Center designed for the World Health Organization (WHO) EOC to monitor, assess, and forecast global pandemic indices, vaccine efficacy distributions, and real-time healthcare capacity loads.

The visual layout rejects generic charts-and-cards dashboards in favor of translucent, glassmorphic HUD overlays, concentric pulsing radar outbreak spreads, and tactical operational dials on top of a full-screen reactive map projection.

---

## 🗺️ System Architecture Overview

```mermaid
graph TD
    subgraph Ingestion Layer
        W[WHO Outbreak Ingestor] --> DB[(PostgreSQL Database)]
        O[OWID Vaccine Ingestor] --> DB
        S[ETL Scheduler Loop] -- Triggers Daily --> W
        S -- Triggers Daily --> O
    end

    subgraph Analytical Core
        DB --> RE[Risk Assessment Engine]
        DB --> LSTM[Multivariate LSTM Predictor]
        DB --> PROP[Prophet Time-Series Engine]
        DB --> AD[Isolation Forest Anomaly Detector]
        DB --> ADV[EOC AI Pandemic Advisor]
    end

    subgraph API Gateway
        R_API[/api/risk] --> RE
        H_API[/api/healthcare] --> DB
        A_API[/api/alerts] --> AD
        F_API[/api/forecast] --> LSTM
        F_API --> PROP
        AD_API[/api/advisor] --> ADV
    end

    subgraph Frontend HUD Interfaces
        Map[Full-Screen Vector Outbreak Map] --> R_API
        Timeline[Timeline Replay Slider] --> Gateway
        Vax[Vaccine Intelligence Overlays] --> Gateway
        HC[Healthcare Capacity Telemetry] --> H_API
        Chat[AI Advisor Terminal] --> AD_API
    end
```

---

## 📂 Command Folder Structure

```
├── backend/
│   ├── data_ingestion/
│   │   ├── owid_ingestor.py      # Ingests immunization and booster datasets
│   │   ├── who_ingestor.py       # Standardizes and loads case/death profiles
│   │   ├── scheduler.py          # Asynchronous, locked daily ETL loops
│   │   └── validators.py         # Pydantic data cleansing and schema guards
│   ├── database/
│   │   ├── models/               # SQLAlchemy schema definitions (UUID primary keys)
│   │   ├── base.py               # Shared metadata base and Audit Mixin
│   │   ├── session.py            # Pre-ping connection pools and dependency injectors
│   │   └── seed.py               # Seeds chronological operational data
│   ├── healthcare/
│   │   ├── router.py             # Telemetry, history, and status updates endpoints
│   │   └── service.py            # ICU load calculus and hospital stress gauges
│   ├── ml/
│   │   ├── anomaly_detection/    # Isolation Forest + DBSCAN anomaly alerts
│   │   ├── lstm/                 # Stacked LSTM forecasting with NumPy fallbacks
│   │   └── prophet/              # Facebook Prophet trend projection engine
│   ├── risk_engine/
│   │   ├── calculator.py         # Composite country risk calculations
│   │   ├── router.py             # Exposure profiles and re-evaluation endpoints
│   │   └── service.py            # Hotspot detection and warning thresholds
│   ├── services/
│   │   └── advisor_engine.py     # AI policy and EOC intervention planner
│   ├── Dockerfile
│   ├── main.py                   # FastAPI application config, CORS, & routers
│   └── requirements.txt          # Python production dependencies
├── frontend/
│   ├── app/
│   │   ├── globals.css           # CRT scanlines, neon overlays, and glass css
│   │   ├── layout.tsx            # Main HTML layouts
│   │   └── page.tsx              # Main command room timeline coordinator
│   ├── components/
│   │   ├── AlertCenter.tsx       # Live outbreak alerts feed and tickers
│   │   ├── AnimatedOutbreakMap.tsx# 60 FPS HTML5 Canvas outbreak arc visualizer
│   │   ├── CommandHeader.tsx     # Digital clocks, indicators, and controls
│   │   ├── ForecastEngine.tsx    # Neural projections and confidence intervals
│   │   ├── HealthcareCapacity.tsx# ICU beds grid, dial loading, and stress speeds
│   │   ├── PandemicAdvisor.tsx   # Floating expert EOC policy chat terminal
│   │   └── VaccineIntelligence.tsx# Antibody decay and booster analysis panels
│   └── Dockerfile
├── docker-compose.yml            # Multi-service container orchestration
└── README.md                     # Operational Deployment Guide
```

---

## ⚡ Quickstart Deployment (Docker Orchestration)

To spin up the database, seed chronological data, run backend ML pipelines, and build the Next.js production frontend:

### 1. Prerequisites
Ensure you have [Docker](https://www.docker.com/) and [Docker Compose](https://docs.docker.com/compose/) installed.

### 2. Orchestrate Container Setup
Navigate to the project root and execute:
```bash
docker-compose up --build -d
```
*This command compiles the FastAPI container, builds the static Next.js production bundles, initializes a PostgreSQL 15 container, verifies health checks, runs database seeds, and launches all microservices.*

### 3. Access Command Center Frontends
* **WHO EOC Situation Room Frontend**: [http://localhost:3000](http://localhost:3000)
* **Interactive API Swagger Center**: [http://localhost:8000/docs](http://localhost:8000/docs)
* **PostgreSQL Server**: Port `5432`

---

## 🏥 Clinical Telemetry Interface (Healthcare Capacity Monitor)

The **Healthcare Capacity Monitor** panel is structured as a dedicated operational HUD:
1. **ICU Bed Matrix Grid**: A 10x10 high-tech grid showing 100 theoretical beds. Green units are unoccupied, Amber are occupied under standard observation, and blinking pulsing red units represent high-demand ventilator loads.
2. **Ventilator Demand Dial**: A glowing circular indicator showing active ventilator loads and supply rates.
3. **Hospital Stress Speedometer**: A linear and color-graded indicator mapping strain indices (calculated dynamically from beds, ventilators, and PPE days reserves).
4. **PPE Reserves & Staff Status**: Real-time quarantine rates and protective shield supply-day counters.

---

## 📡 REST API Gateway Directory

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| **GET** | `/api/health` | Diagnostics check on server and daily ETL ingestion loops. |
| **GET** | `/api/alerts` | Live polling of emerging outbreaks, shortages, and mutations. |
| **GET** | `/api/situation-room` | Outbreak maps, case rates, and threat indices by date. |
| **GET** | `/api/healthcare/global` | ICU occupancies, ventilator usage, and stresses by date. |
| **GET** | `/api/healthcare/country/{code}` | Historical capacity trajectories (timeline graphs). |
| **POST**| `/api/healthcare/update` | Register fresh infrastructure load entries. |
| **GET** | `/api/risk/global` | Exposure indexes for coloring the vector EOC world map. |
| **GET** | `/api/risk/country/{code}` | Calculated travel risk matrices and transmission loads. |
| **GET** | `/api/forecast/country/{code}` | 7, 14, 30 days LSTM & Prophet forecasts with confidence limits. |
| **GET** | `/api/advisor/sector/{code}` | Detailed AI policy intervention report generation. |

---

## 🧪 Verification & Operational Checks

To verify backend server models and test risk calculation math in your local environment:

1. **Install Local Python virtual environment**:
   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate  # On Windows use: venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **Run Engine Mathematical Unit Tests**:
   ```bash
   python -m unittest backend/risk_engine/test_engine.py
   ```

3. **Verify Database Seeding Directly**:
   ```bash
   python backend/database/seed.py
   ```
