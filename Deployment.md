# Production Deployment Specification

This document outlines deployment pipelines, server environments, HTTPS requirements, and failover steps.

---

## 🌐 1. Platform Infrastructure

The GPIS production architecture spans multiple cloud-provider systems:

```
┌─────────────────────────────────┐
│     Next.js Frontend            │
│     (Vercel Hosting)            │
└────────────────┬────────────────┘
                 │
                 │ (Secure HTTP / CORS Authorized)
                 ▼
┌─────────────────────────────────┐      ┌───────────────────────────┐
│     FastAPI Backend Gateway     ├─────►│    PostgreSQL Database    │
│     (Render or Railway)         │      │    (Railway or Supabase)  │
└────────────────┬────────────────┘      └───────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────┐
│     Redis Cloud Cache Layer     │
│     (In-memory, 300s TTL)       │
└─────────────────────────────────┘
```

---

## 🚀 2. Environmental Parameters & Secrets

The following parameters must be configured in each host dashboard before deployment:

### Backend Environments (Render or Railway)
* `DATABASE_URL`: Connection string to PostgreSQL instance (e.g. `postgresql://...`).
* `REDIS_URL`: Connection string to Redis instance (e.g. `redis://...`).
* `JWT_SECRET_KEY`: Cryptographically secure random secret keys.
* `ALLOWED_ORIGINS`: Restricted CORS domains (e.g. `https://who-pandemic-intel.vercel.app`).
* `PORT`: Dynamically configured by the host container router (e.g. `8000`).

### Frontend Environments (Vercel)
* `NEXT_PUBLIC_API_URL`: Root URL of the FastAPI gateway (e.g. `https://api.intel.who.int`).
* `NEXT_PUBLIC_MAPBOX_ACCESS_TOKEN`: Mapbox vector tile security token.

---

## 🛡️ 3. Security Certifications & Configuration

### A. SSL/TLS Certificates
Natively managed by Vercel and Render/Railway. Requests are terminated over secure HTTPS ports (`443`) and automatically redirect raw HTTP requests (`80`).

### B. Security Headers
FastAPI responses append headers preventing clickjacking, scripting injections, and MIME sniffing:
* `X-Frame-Options: DENY`
* `X-Content-Type-Options: nosniff`
* `X-XSS-Protection: 1; mode=block`
* `Strict-Transport-Security: max-age=31536000; includeSubDomains`
* `Content-Security-Policy: default-src 'none'; frame-ancestors 'none';`

---

## 🔄 4. Disaster Recovery & Rollback Strategy

### A. Frontend Rollback
1. Navigate to the **Vercel Project Dashboard** $\rightarrow$ **Deployments**.
2. Identify the last validated working deployment hash.
3. Click the options menu and select **Rollback**. The CDN updates traffic within 5 seconds.

### B. Backend Rollback
1. Navigate to the **Render / Railway Deployment logs**.
2. Select **Rollback to Build** on the working commit card.
3. The platform initiates a rolling restart (prevents downtime by keeping old containers active until the rollback container passes the `/api/health` test).
