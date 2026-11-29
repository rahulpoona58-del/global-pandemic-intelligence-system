# AI Pandemic Advisor Configuration & Architecture

The AI Pandemic Advisor operates as an **evidence-based public health intelligence assistant** backed exclusively by database observations, verified ingest feeds, anomaly explanations, risk factor breakdowns, and ML forecast tables.

## Supported Features
1. **Available Data Summary**: Reports database coverage, country counts, ingested diseases, active sources, and last-updated timestamps.
2. **Outbreak Summarization**: Summarizes active outbreak metrics (`PandemicMetric`), recent bulletins (`NewsReport`), and multi-disease surveillance (`PublicHealthRecord`).
3. **Unusual Metric Change Explanations**: Invokes Isolation Forest + DBSCAN feature attribution (`AnomalyDetectionService`) and distinguishes sustained outbreaks from single-day reporting spikes.
4. **Country-Level Risk Score Explanations**: Invokes `RiskAssessmentService.explain_country_risk` showing factor weights (`+0.25`, `+0.20`, `+0.25`, `+0.15`, `-0.15`), observed vs defaulted inputs, and observed/predicted separation.
5. **Forecast Summaries**: Summarizes stored `Forecast` trajectories (`LSTM-Neural`, `Prophet-Ensemble`) labeled strictly as **PREDICTED** with confidence bounds and non-medical disclaimers.
6. **Country & Region Comparisons**: Compares caseloads, mortality, vaccination coverage, ICU stress, and risk indices across countries or WHO regions.
7. **Healthcare Capacity Indicators**: Explains ICU bed utilization, ventilator utilization, staff infections, PPE reserves, and hospital stress index.
8. **Source Citations & Freshness**: Returns clickable source URLs and database last-updated / ingestion timestamps.

## Backend LLM Provider Configuration

All external LLM credentials **must stay strictly on the backend**. Never place API keys in `frontend/`.

| Environment Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `LLM_PROVIDER` | No | Auto-detect | `openai`, `gemini`, or `local` |
| `OPENAI_API_KEY` | For OpenAI | Unset | Backend OpenAI (or compatible gateway) secret key |
| `OPENAI_BASE_URL` | No | `https://api.openai.com/v1` | Optional OpenAI-compatible endpoint URL |
| `LLM_MODEL` / `OPENAI_MODEL` | No | `gpt-4o-mini` / `gemini-2.0-flash` | Model identifier used by configured provider |
| `GEMINI_API_KEY` | For Gemini | Unset | Backend Google Gemini API key |

When no external LLM key is configured—or if an upstream LLM call fails—the advisor safely falls back to `LocalDeterministicProvider` and reports `provider_used` without fabricating outbreak numbers.
