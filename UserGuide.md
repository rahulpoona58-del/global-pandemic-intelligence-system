# Emergency Operations Command (EOC) User Guide

This guide is designed for World Health Organization (WHO) and public health operators using the Global Pandemic Intelligence System (GPIS).

---

## 🔐 1. Gateway Access & Authorization

Before launching the HUD overlays, operators must authenticate to verify role clearance:

```
┌────────────────────────────────────────────────────────┐
│             WHO EOC SECURITIES PORTAL                  │
├───────────────────────────┬────────────────────────────┤
│                           │  Role Presets:             │
│   [ Canvas Rotating Globe │  • Admin (Full access)     │
│     Surveillance Data     │  • Researcher (Read-only)  │
│     Visualizer ]          │  • Operator (Surveillance) │
│                           │                            │
│                           │  [ Login via SSO / Email ] │
└───────────────────────────┴────────────────────────────┘
```

### Local Development Authentication
For local development setups seeded via `python -m backend.database.seed`, sign in through the gateway login screen with a provisioned operator account configured in your local seed/environment setup. Never hardcode production credentials in client code or documentation.

---

## 🖥️ 2. Situation Room Controls & HUD Layout

The command center presents a single unified interface partitioned into panels:

1. **Global Threat Banner (Top)**: Displays the active threat index phase, monitored countries count, verified outbreak count, and systemic API status metrics.
2. **Surveillance Map (Center)**: Mapbox GL GIS projection mapping epicenters and active outbreak transmission lines.
3. **Outbreak Alerts / AI Disease Verification (Left)**:
   * **Alerts Feed**: Chronological list of active events.
   * **AI Disease Intel Feed**: Public news articles. Click **"AI Verify"** to run the evidence-verification parser on the selected article to verify its validity.
4. **Forecast & Genetics Engine (Right)**:
   * **Telemetry**: Vaccination counts and outbreak delta trackers.
   * **Projections**: Actual case trends mapped against LSTM and Prophet projections.
   * **Genetics**: Mutation lineage listings and cases per country code.
5. **Timeline Scrubber Playback (Bottom)**: Slide back and forth to re-evaluate how threats evolved historically.

---

## 📡 3. Step-by-Step Outbreak Verification

To verify an emerging pandemic claim using the AI Verification Core:

1. Locate the **AI Disease Intel** tab on the left panel.
2. Select any news card (e.g. *Nipah outbreak Kozhikode*).
3. Click the **"AI Verify"** action button.
4. The system initiates an evidence scan and returns an operational verdict:
   * <span style="color:#2E7D32">**CONFIRMED**</span>: Claim matches verified official reports.
   * <span style="color:#0F4C81">**LIKELY_TRUE**</span>: High evidence density, but pending final official registries confirmation.
   * <span style="color:#ED6C02">**UNVERIFIED**</span>: Insufficient data found in current evidence libraries.
   * <span style="color:#D32F2F">**LIKELY_FALSE**</span>: Direct contradictions found in CDC/WHO databases.
