export function getApiBaseUrl(): string {
  if (process.env.NEXT_PUBLIC_API_URL) {
    return process.env.NEXT_PUBLIC_API_URL.replace(/\/$/, "");
  }
  if (typeof window !== "undefined") {
    if (window.location.hostname === "localhost") {
      return "http://localhost:8000";
    }
    if (window.location.hostname === "127.0.0.1") {
      return "http://127.0.0.1:8000";
    }
    return "";
  }
  if (process.env.NODE_ENV === "development" && !process.env.VERCEL) {
    return "http://localhost:8000";
  }
  return "";
}

export async function fetchEOC<T = any>(
  endpoint: string,
  token?: string,
  init?: RequestInit
): Promise<T> {
  const base = getApiBaseUrl();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(init?.headers as Record<string, string> | undefined),
  };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const res = await fetch(`${base}${endpoint}`, {
    ...init,
    headers,
  });

  if (!res.ok) {
    let message = `HTTP ${res.status} (${res.statusText})`;
    try {
      const errBody = await res.json();
      if (errBody?.detail) {
        message = typeof errBody.detail === "string" ? errBody.detail : JSON.stringify(errBody.detail);
      }
    } catch {
      // Ignore parse failure
    }
    throw new Error(message);
  }
  return res.json() as Promise<T>;
}

export interface CountryRecord {
  id: string;
  code: string;
  name: string;
  latitude: number;
  longitude: number;
  population: number;
  region: string | null;
}

export interface LiveOutbreakRecord {
  country_id: string;
  country_code: string;
  country_name: string;
  date: string;
  active_cases: number;
  cumulative_cases: number;
  cumulative_deaths: number;
  daily_new_cases: number;
  daily_new_deaths: number;
  recovered_cases: number;
  transmission_rate: number | null;
  threat_level: string;
}

export interface RiskScoreRecord {
  country_id: string;
  country_code: string;
  country_name: string;
  date: string;
  overall_risk_score: number;
  travel_risk_score: number;
  healthcare_strain_score: number;
  transmission_index: number;
}

export interface RiskFactorDetail {
  factor: string;
  weight: number;
  raw_value: any;
  sub_score: number;
  weighted_contribution: number;
  data_origin: "OBSERVED" | "DEFAULT_MISSING" | "PREDICTED";
  description: string;
}

export interface RiskExplanationResponse {
  success: boolean;
  country_code: string;
  country_name: string;
  observed_risk_assessment: {
    data_classification: string;
    observation_date: string;
    source_name: string | null;
    composite_risk_score: number;
    travel_risk_score: number;
    transmission_index: number;
    formula: string;
    factors: RiskFactorDetail[];
  };
  predicted_forecast_outlook: {
    data_classification: string;
    note: string;
    horizons: Array<{
      model_name: string;
      forecast_date: string;
      target_date: string;
      predicted_cases: number;
      predicted_deaths: number | null;
      confidence_lower: number;
      confidence_upper: number;
    }>;
  };
  medically_validated: boolean;
  disclaimer: string;
}

export interface SourceFreshnessItem {
  source_name: string;
  source_type: string;
  source_url: string | null;
  is_active: boolean;
  availability_status: string;
  is_stale: boolean;
  freshness_age_hours: number | null;
  last_successful_update: string | null;
  last_attempt_timestamp: string | null;
  last_attempt_status: string | null;
  last_error: string | null;
  latest_observation_date: string | null;
  total_records_stored: number;
  status_message: string;
}

export interface IngestionStatusResponse {
  overall_availability: string;
  stale_threshold_hours: number;
  checked_at: string;
  last_successful_global_sync: string | null;
  total_sources: number;
  available_sources: number;
  unavailable_sources: string[];
  stale_sources: string[];
  total_public_health_records: number;
  sources: SourceFreshnessItem[];
}
