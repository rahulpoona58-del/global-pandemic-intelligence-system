# System Design Specification

This document details the system design, core modules, data modeling decisions, and AI pipelines of the Global Pandemic Intelligence & Verification Platform.

---

## 🏛️ 1. Global System Architecture

The platform operates on a layered architecture separating raw ingestion loops from high-trust analytical systems, securely guarded by a credentials API layer.

```mermaid
graph TD
    subgraph Data Ingestion Tier
        FeedIn[Outbreak News Scrapers] --> IngestSvc[Ingestion Service]
        OWID[OWID Telemetry ETL] --> IngestSvc
    end

    subgraph Storage Tier
        IngestSvc --> DB[(PostgreSQL Main DB)]
        IngestSvc --> Cache[(Redis Cache Layer)]
    end

    subgraph Analytical & AI Core
        DB --> VerifyEng[Disease Verification Engine]
        DB --> ForecastEng[AI Time-Series Forecasts]
        DB --> RAG[RAG Semantic Advisor]
        LLM[Pathogen LLM Model] <--> VerifyEng
        LLM <--> RAG
    end

    subgraph API Gateway Tier
        VerifyEng --> Gateway[FastAPI Router]
        ForecastEng --> Gateway
        RAG --> Gateway
        Cache --> Gateway
    end

    subgraph Presentation Tier
        Gateway --> ClientApp[Next.js Dashboard]
    end

    style LLM fill:#e0f2fe,stroke:#0369a1,stroke-width:2px
    style DB fill:#f1f5f9,stroke:#475569,stroke-width:2px
    style Cache fill:#fee2e2,stroke:#b91c1c,stroke-width:2px
```

---

## 🔬 2. AI Outbreak Verification Pipeline

Outbreak reports are analyzed for evidence matches before categorizing outbreak severity levels. The platform enforces evidence-only classifications.

```mermaid
sequenceDiagram
    autonumber
    ClientApp->>Gateway: POST /api/verify {report_id}
    Gateway->>VerifyEng: Load Raw News Report
    VerifyEng->>LLM: Step A: Extract claims (Pathogen, Location, Cases)
    LLM-->>VerifyEng: Claim JSON Map
    VerifyEng->>DB: Step B: Search registered EOC records
    DB-->>VerifyEng: Return Matching Target Records
    VerifyEng->>VerifyEng: Step C: Calculate Confidence Index & Alignment Deviation
    VerifyEng->>DB: Step D: Write VerificationResult
    VerifyEng-->>ClientApp: Return verified output (Badge, Summary, Trust %)
```

---

## 📈 3. AI Forecasting & Time-Series Projections

The forecasting service uses a dual-engine architecture to predict infection vectors:
1. **Ensemble Prophet Engine**: Fits trend-line cycles and seasonal anomalies (e.g., vaccination waves, weekend lags).
2. **Genomic LSTM (Long Short-Term Memory) Network**: Captures transmission velocities of specific mutated lineages (such as antibody escape coefficients).

---

## 🛡️ 4. Security & Role-Based Access Control (RBAC)

All endpoints require JWT authorization containing user identifiers and clearance keys:
* **Admin**: Grants permission to manage system alerts, override claims verification, and adjust configuration settings.
* **Analyst**: Allows data ingestion pipelines to run and telemetry indicators to update.
* **Researcher**: Read-only dashboard access with active RAG Advisor capabilities.

---

## ⚡ 5. Performance & Caching Policies

To maintain sub-second response times across the globe:
* **Redis Caching**: Cached endpoints return active outbreaks and threat levels instantly (TTL: 5 minutes).
* **Index Strategy**: Tables are indexed by `country_code`, `lineage`, `severity`, and `email` to prevent slow table-scans.
