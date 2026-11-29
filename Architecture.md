# System Architecture & Component Design

This document details the architectural layout, data flow pipelines, and analytical engine integrations of the Global Pandemic Intelligence System (GPIS).

---

## 🗺️ 1. Global Layered Architecture

The system is built on a modular four-tier architecture separating data ingestion, storage, analytical processing, and client presentation.

```mermaid
graph TD
    subgraph Data Ingestion & ETL Layer
        OWID[OWID Ingestion Engine] --> DB[(PostgreSQL Database)]
        WHO[WHO Outbreak Ingestor] --> DB
        News[Disease News Ingestor] --> DB
        ETL[ETL Scheduler Loop] -- Async triggers --> OWID
        ETL -- Async triggers --> WHO
        ETL -- Async triggers --> News
    end

    subgraph Analytical Core & AI Verification
        DB --> Risk[Composite Risk Engine]
        DB --> LSTM[Multivariate LSTM Model]
        DB --> Prophet[Prophet Time-Series Engine]
        DB --> RAG[RAG Semantic Advisor]
        DB --> Verify[Evidence Verification Engine]
        LLM[OpenAI / RAG Core] <--> RAG
        LLM <--> Verify
    end

    subgraph API Gateway
        API_Risk[/api/risk] --> Risk
        API_Vax[/api/healthcare] --> DB
        API_Mut[/api/mutations] --> DB
        API_News[/api/news] --> DB
        API_Verify[/api/verify] --> Verify
        API_Chat[/api/advisor/chat] --> RAG
    end

    subgraph Frontend EOC Dashboard
        Map[World Outbreak Surveillance Map] --> API_Risk
        Feed[Outbreak Feed & AI Verification] --> API_News
        Feed --> API_Verify
        Forecast[Forecast & Genetics Panels] --> API_Mut
        Advisor[AI Chat Terminal Overlay] --> API_Chat
    end

    style LLM fill:#e0f2fe,stroke:#0369a1,stroke-width:2px
    style DB fill:#f1f5f9,stroke:#475569,stroke-width:2px
```

---

## 📡 2. Key Data Flow Pipelines

### A. AI Disease Outbreak Verification Flow
The verification engine does not class reports arbitrarily, but executes an evidence-backed verification cycle to output standard public health verity ratings (`CONFIRMED`, `LIKELY_TRUE`, `UNVERIFIED`, `CONFLICTING_EVIDENCE`, `LIKELY_FALSE`).

```mermaid
sequenceDiagram
    autonumber
    Operator->>Frontend: Click "AI Verify" on news report
    Frontend->>API Gateway: POST /api/verify {report_id} (Bearer JWT)
    API Gateway->>Verification Engine: Initialize verification task
    Verification Engine->>Claim Extractor: Run parser on news content
    Claim Extractor-->>Verification Engine: Structured claims (Disease, Location, Case Count)
    Verification Engine->>Evidence Collector: Search official registries (WHO, CDC, Gov sites)
    Evidence Collector-->>Verification Engine: Retrieve matching evidence rows
    Verification Engine->>Verification Engine: Calculate confidence & alignment thresholds
    Verification Engine->>Database: Write VerificationResult & History logs
    Verification Engine-->>Frontend: Return verification payload
    Frontend->>Operator: Render validation badges & trust indicators
```

### B. SSO & Credentials Authentication Flow
GPIS uses custom JSON Web Tokens (JWT) to secure endpoints. Clearance roles (`Admin`, `Researcher`, `Operator`) are assigned to restrict write operations:

```mermaid
sequenceDiagram
    Operator->>Login Screen: Input credentials or click SSO
    Login Screen->>API: POST /api/auth/login
    API->>Database: Match password hash / verify status
    Database-->>API: Active User Record
    API->>API: Sign Access JWT (Claims: sub, role, email)
    API-->>Login Screen: Return Access Token & Refresh Token
    Login Screen->>Client State: Save JWT in memory / local session
    Client State->>API: GET /api/situation-room (Header: Bearer Token)
    API->>API: Validate Signature, Check Role Permissions
    API-->>Client State: Render protected dashboard telemetry
```

---

## 🧠 3. Analytical & Forecasting Core

1. **Multivariate LSTM Models**:
   * Uses neural network forecasting to project outbreak curves 7, 14, and 30 days into the future.
   * Leverages historical cases, current immunization rates, and density coefficients.
2. **Prophet Forecasting Engine**:
   * Analyzes long-term trend seasonalities and anomalies.
   * Accounts for cyclical vaccination updates and holiday reporting lags.
3. **Composite Risk Calculator**:
   * Computes individual country risk threat levels dynamically.
   * Equation:
     \[\text{Risk Score} = w_1 \cdot \text{Case Velocity} + w_2 \cdot \text{ICU Occupancy} + w_3 \cdot (1 - \text{Vaccination Rate})\]
