# Database Schema Specification

This document details the database architecture, table schemas, indexes, and constraints for the Global Pandemic Intelligence System.

---

## 🗺️ 1. Entity Relationship (ER) Diagram

```mermaid
erDiagram
    users {
        UUID id PK
        VARCHAR email UK
        VARCHAR hashed_password
        VARCHAR role
        BOOLEAN is_active
    }
    countries {
        VARCHAR code PK
        VARCHAR name
        FLOAT population
    }
    alerts {
        UUID id PK
        VARCHAR country_code FK
        VARCHAR severity
        VARCHAR type
        TEXT description
        DATETIME created_at
    }
    mutations {
        UUID id PK
        VARCHAR country_code FK
        VARCHAR lineage
        INTEGER detected_cases
        DATETIME date_detected
    }
    news_reports {
        UUID id PK
        VARCHAR disease
        VARCHAR country
        VARCHAR state
        VARCHAR city
        INTEGER reported_cases
        INTEGER reported_deaths
        VARCHAR source
        VARCHAR url
        DATETIME publication_date
    }
    verification_results {
        UUID id PK
        UUID report_id FK
        VARCHAR status
        FLOAT confidence_score
        TEXT analysis_summary
        DATETIME evaluated_at
    }

    countries ||--o{ alerts : "raises"
    countries ||--o{ mutations : "harbors"
    news_reports ||--|| verification_results : "verified-by"
```

---

## 🗄️ 2. Detailed Table Specifications

### A. Users Table (`users`)
Stores operator credentials and RBAC authorization clearances.
* **Fields**:
  * `id`: `UUID` (Primary Key)
  * `email`: `VARCHAR(255)` (Unique Constraint, Indexed)
  * `hashed_password`: `VARCHAR(255)`
  * `role`: `VARCHAR(50)` (Indexed via `ix_users_role`)
  * `is_active`: `BOOLEAN` (Default: `True`)

### B. Mutations Table (`mutations`)
Tracks genomic variations and strain lineages.
* **Fields**:
  * `id`: `UUID` (Primary Key)
  * `country_id`: `VARCHAR(10)` (Foreign Key $\rightarrow$ `countries.code`)
  * `lineage`: `VARCHAR(100)` (Indexed via `ix_mutations_lineage`)
  * `detected_cases`: `INTEGER`
  * `date_detected`: `DATE`
* **Constraints**:
  * `UNIQUE(country_id, lineage)`: Ensures a specific variant is registered only once per country territory.

### C. News Reports Table (`news_reports`)
Contains standardized claims scraped from news channels and official notifications.
* **Fields**:
  * `id`: `UUID` (Primary Key)
  * `disease`: `VARCHAR(150)`
  * `country`: `VARCHAR(100)`
  * `state`: `VARCHAR(150)`
  * `city`: `VARCHAR(150)`
  * `reported_cases`: `INTEGER`
  * `reported_deaths`: `INTEGER`
  * `source`: `VARCHAR(250)`
  * `url`: `VARCHAR(500)`
  * `publication_date`: `DATE`

### D. Verification Results Table (`verification_results`)
Contains AI verification parameters, evidence logs, and trust indices.
* **Fields**:
  * `id`: `UUID` (Primary Key)
  * `report_id`: `UUID` (Foreign Key $\rightarrow$ `news_reports.id`)
  * `status`: `VARCHAR(50)` (Values: `CONFIRMED`, `LIKELY_TRUE`, `UNVERIFIED`, `CONFLICTING_EVIDENCE`, `LIKELY_FALSE`)
  * `confidence_score`: `FLOAT`
  * `analysis_summary`: `TEXT`
  * `evaluated_at`: `DATETIME`

---

## ⚡ 3. Index Registry

To ensure sub-second response times on dashboard operations, the following databases indexes are implemented:

| Index Name | Table | Column(s) | Purpose |
| :--- | :--- | :--- | :--- |
| `ix_users_email` | `users` | `email` | Rapid login validation lookup |
| `ix_users_role` | `users` | `role` | RBAC route guard permission check |
| `ix_alerts_severity` | `alerts` | `severity` | Threat banner aggregates |
| `ix_alerts_type` | `alerts` | `type` | Left panel feed sorting |
| `ix_mutations_lineage`| `mutations` | `lineage` | Lineage lookup filters |
| `uq_country_lineage` | `mutations` | `country_id, lineage` | Avoid duplicate lineage registrations |
