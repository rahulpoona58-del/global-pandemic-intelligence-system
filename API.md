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
Retrieves aggregated outbreak metrics, country boundaries threat status, and timeline data.
* **Query Parameters**:
  * `date`: `YYYY-MM-DD` (Optional, defaults to current UTC date)
* **Headers**: `Authorization: Bearer <JWT>`
* **Success Response (200 OK)**:
  ```json
  {
    "date": "2026-08-07",
    "global_threat_index": 34.5,
    "countries": {
      "US": { "threat_level": "ELEVATED", "active_cases": 12450 },
      "IN": { "threat_level": "STABLE", "active_cases": 4500 }
    }
  }
  ```

---

## 🧬 3. Mutation Intelligence (`/api/mutations`)

### GET `/api/mutations`
Retrieves all recorded mutations and lineage data worldwide.
* **Headers**: `Authorization: Bearer <JWT>`
* **Success Response (200 OK)**:
  ```json
  [
    {
      "id": "e8a2a0d1-...",
      "country_code": "IN",
      "lineage": "BA.2.86",
      "detected_cases": 124,
      "date_detected": "2026-05-12"
    }
  ]
  ```

### GET `/api/mutations/{country_code}`
Retrieves recorded lineages and case counts for a specific country.
* **Headers**: `Authorization: Bearer <JWT>`
* **Success Response (200 OK)**:
  ```json
  [
    {
      "lineage": "BA.2.86",
      "detected_cases": 124,
      "date_detected": "2026-05-12"
    }
  ]
  ```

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
    "report_id": "f51270b2-..."
  }
  ```
* **Success Response (200 OK)**:
  ```json
  {
    "status": "CONFIRMED",
    "confidence_score": 92.5,
    "analysis_summary": "Extracted claim matches official WHO surveillance bulletin reference Ref-451.",
    "evidence_sources": [
      {
        "provider": "WHO Outbreak Ingestor",
        "reference_id": "Ref-451",
        "trust_rating": 95
      }
    ]
  }
  ```

---

## 💬 5. EOC Advisor Chat Core (`/api/advisor/chat`)

### POST `/api/advisor/chat`
Submits a query to the policy advisor RAG pipeline to generate interventions.
* **Headers**: `Authorization: Bearer <JWT>`
* **Request Body**:
  ```json
  {
    "message": "Generate draft isolation protocols for Kozhikode, India regarding Nipah."
  }
  ```
* **Success Response (200 OK)**:
  ```json
  {
    "response": "### EOC Recommended Protocol...\n1. Establish a 10km buffer zone...\n2. Quarantine all direct contacts..."
  }
  ```
