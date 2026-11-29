# REST API Gateway Specification

This document details the REST API endpoints exposed by the Global Pandemic Intelligence System (GPIS) backend.

---

## 🔐 1. EOC Access Management (`/api/auth`)

### POST `/api/auth/login`
Authenticates operator email and password. Returns access and refresh JSON Web Tokens.
* **Request Body**:
  ```json
  {
    "email": "operator@who.int",
    "password": "password"
  }
  ```
* **Success Response (200 OK)**:
  ```json
  {
    "access_token": "eyJhbG...",
    "refresh_token": "eyJhbG...",
    "token_type": "bearer",
    "role": "admin",
    "email": "operator@who.int",
    "full_name": "EOC Operator"
  }
  ```

### POST `/api/auth/refresh`
Exchanges a long-lived refresh token for a short-lived access token.
* **Request Body**:
  ```json
  {
    "refresh_token": "eyJhbG..."
  }
  ```
* **Success Response (200 OK)**:
  ```json
  {
    "access_token": "eyJhbG...",
    "token_type": "bearer"
  }
  ```

---

## 🗺️ 2. Situation Room & Geography (`/api/situation-room`)

### GET `/api/situation-room`
Retrieves aggregated outbreak metrics across global sectors keyed by ISO-3 country code.
* **Query Parameters**:
  * `target_date`: `YYYY-MM-DD` (Optional, defaults to latest database telemetry date)
  * `skip`, `limit`: Pagination controls
* **Success Response (200 OK)**:
  ```json
  {
    "USA": {
      "country_name": "United States",
      "date": "2026-11-08",
      "active_cases": 0,
      "cumulative_cases": 103436829,
      "cumulative_deaths": 1127152,
      "daily_new_cases": 0,
      "daily_new_deaths": 0,
      "recovered_cases": 0,
      "transmission_rate": null,
      "threat_level": "LOW"
    }
  }
  ```

---

## 🧬 3. Mutation Intelligence (`/api/mutations`)

### GET `/api/mutations`
Retrieves all recorded mutations and lineage data worldwide.
* **Success Response (200 OK)**:
  ```json
  [
    {
      "id": "e8a2a0d1-...",
      "country_code": "IND",
      "country_name": "India",
      "variant_name": "BA.2.86",
      "lineage": "BA.2.86",
      "first_detected_date": "2026-05-12",
      "transmission_increase_pct": 24.5,
      "immune_evasion_score": 0.65,
      "severity_multiplier": 1.1
    }
  ]
  ```

### GET `/api/mutations/country/{code}`
Retrieves recorded lineages and severity/transmissibility metadata for a specific country (ISO-3 code).
* **Success Response (200 OK)**: Returns `List[MutationResponse]`.

---

## 📡 4. AI Disease News Ingestion & Verification (`/api/news`, `/api/verify`)

### GET `/api/news`
Retrieves ingested public health reports from external feeds.
* **Headers**: `Authorization: Bearer <JWT>`
* **Success Response (200 OK)**:
  ```json
  [
    {
      "id": "f51270b2-...",
      "disease": "Nipah Virus",
      "country": "India",
      "state": "Kerala",
      "city": "Kozhikode",
      "reported_cases": 12,
      "reported_deaths": 3,
      "source": "Manorama Online",
      "url": "https://...",
      "publication_date": "2026-08-06"
    }
  ]
  ```

### POST `/api/verify`
Triggers the AI Verification Engine to evaluate claims inside a news report.
* **Headers**: `Authorization: Bearer <JWT>`
* **Request Body**:
  ```json
  {
    "news_report_id": "f51270b2-..."
  }
  ```
* **Success Response (200 OK)**:
  ```json
  {
    "id": "a1b2c3d4-...",
    "news_report_id": "f51270b2-...",
    "status": "CONFIRMED",
    "confidence_score": 92.5,
    "evidence_summary": "Extracted claim matches official WHO surveillance bulletin reference.",
    "reasoning": "...",
    "evidence_sources": [
      {
        "provider_name": "WHO Outbreak Ingestor",
        "source_url": "https://www.who.int/...",
        "claim_supported": true,
        "snippet": "..."
      }
    ]
  }
  ```

---

## 💬 5. EOC Advisor Chat Core (`/api/advisor/chat`)

### POST `/api/advisor/chat`
Submits a query to the evidence-grounded RAG advisor pipeline.
* **Headers**: `Authorization: Bearer <JWT>`
* **Request Body**:
  ```json
  {
    "query": "Explain USA risk score and latest outbreak surveillance."
  }
  ```
* **Success Response (200 OK)**:
  ```json
  {
    "query": "Explain USA risk score and latest outbreak surveillance.",
    "response": "...",
    "sources": [],
    "citations": [],
    "data_last_updated": "2026-11-29T...",
    "provider_used": "local_grounded_engine",
    "fallback_reason": null,
    "medically_validated": false,
    "disclaimer": "..."
  }
  ```
