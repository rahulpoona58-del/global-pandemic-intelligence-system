# Changelog

All notable changes to the Global Pandemic Intelligence System (GPIS) project will be documented in this file.

---

## [1.0.0] - 2026-08-07

### Added
* **WHO EOC Light Theme**: Shifted the platform into a clinical, light-mode interface using WHO Blue (`#0F4C81`), Emergency Red (`#D32F2F`), and Background Gray (`#F5F7FA`) styling tokens.
* **Apple Vision Pro Authentication**: Full-screen split-gateway portal with a rotating Three.js WebGL globe mapping active monitored hotspots.
* **Reusable UI Components**: Integrated 20 design primitives (buttons, panels, cards, filters) inside `DesignSystem.tsx`.
* **Enterprise Widgets Suite**: Modularized widgets for health telemetry, vaccine coverage, mutation logs, and forecast metrics inside `IntelligenceModules.tsx` and `EnterpriseIntelligence.tsx`.
* **Diagnostic Loader Skeletons**: Global loaders (`loading.tsx`), errors boundaries (`error.tsx`), and route fallbacks (`not-found.tsx`).

### Changed
* **System Scanlines Removal**: Removed CRT monitor overlays and glow variables to match regulatory CDC/WHO styling conventions.
* **Mapbox Fallback**: Map components fall back to flat SVG projection layouts if client network lines or access tokens are offline.

### Hardened
* **JWT Clearance Checks**: Role-based access gates validate access and refresh tokens.
* **Security Headers**: Standard HSTS, CORS allowed origins list, and in-memory rate-limiters are active.

---

## [0.2.0] - 2026-05-30

### Added
* AI news scraper ingestion framework.
* Outbreak evidence verification logic comparing claims against registry databases.
* Prophet and LSTM case projection algorithms.

---

## [0.1.0] - 2026-04-15
* Initial prototype with simple database schemas and Mapbox displays.
