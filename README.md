# WHO Global Operations Emergency Center // Pandemic Intelligence System

A production-grade, tactical Command Operations Center designed for the World Health Organization (WHO) EOC to monitor, assess, and forecast global pandemic indices, vaccine efficacy distributions, and real-time healthcare capacity loads.

---

## 📚 System Documentation Directory

Complete system specification sheets, developer guides, and operating protocols are available below:

* **[System Architecture Guide](file:///c:/Users/rahul/Desktop/VSCode_Projects/Global%20Pandemic%20Intelligence%20System/Architecture.md)**: Architectural maps, layers, and RAG/verification core structures.
* **[REST API Gateway Spec](file:///c:/Users/rahul/Desktop/VSCode_Projects/Global%20Pandemic%20Intelligence%20System/API.md)**: Router paths, payloads, and response schemas for all EOC modules.
* **[Database Schema Design](file:///c:/Users/rahul/Desktop/VSCode_Projects/Global%20Pandemic%20Intelligence%20System/Database.md)**: ER diagrams, index listings, constraints, and tables specifications.
* **[Production Deployment Manual](file:///c:/Users/rahul/Desktop/VSCode_Projects/Global%20Pandemic%20Intelligence%20System/Deployment.md)**: Vercel, Render/Railway pipelines, HTTPS, and disaster rollback strategies.
* **[Developer Setup Manual](file:///c:/Users/rahul/Desktop/VSCode_Projects/Global%20Pandemic%20Intelligence%20System/DeveloperGuide.md)**: Dev configs, virtual environments, migrations, and quality assurance test suites.
* **[Command Center User Guide](file:///c:/Users/rahul/Desktop/VSCode_Projects/Global%20Pandemic%20Intelligence%20System/UserGuide.md)**: HUD panels guide, operational login presets, and outbreak verification workflows.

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

## ⚡ Quickstart Deployment (Docker Orchestration)

To spin up the database, seed chronological data, run backend ML pipelines, and build the Next.js production frontend:

### 1. Prerequisites
Ensure you have [Docker](https://www.docker.com/) and [Docker Compose](https://docs.github.com/) installed.

### 2. Orchestrate Container Setup
Navigate to the project root and execute:
```bash
docker-compose up --build -d
```
*This command compiles the FastAPI container, builds the static Next.js production bundles, initializes a PostgreSQL container, verifies health checks, runs database seeds, and launches all microservices.*

### 3. Access Command Center Frontends
* **WHO EOC Situation Room Frontend**: [http://localhost:3000](http://localhost:3000)
* **Interactive API Swagger Center**: [http://localhost:8000/docs](http://localhost:8000/docs)
* **PostgreSQL Server**: Port `5432`
