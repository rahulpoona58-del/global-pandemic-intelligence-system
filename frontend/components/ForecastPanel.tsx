"use client";

import React, { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  AlertTriangle,
  Dna,
  Info,
  Loader2,
  RefreshCw,
  ShieldCheck,
  TrendingUp,
} from "lucide-react";
import {
  Area,
  Bar,
  CartesianGrid,
  ComposedChart,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { fetchEOC } from "@/lib/api";

interface ForecastPanelProps {
  countryCode: string;
  countryName: string;
  pandemicHistory: any[];
  vaccineHistory: any[];
  forecasts: any[];
  onRefreshForecasts: () => void;
  token: string;
  timeWindowDays?: number;
  isLoadingHistory?: boolean;
}

interface EvaluationResponse {
  evaluated: boolean;
  country_code: string;
  models?: {
    lstm?: {
      mae?: number;
      rmse?: number;
      mape?: number;
      mean_horizon_mae?: number;
      mean_horizon_rmse?: number;
      by_horizon?: Record<string, { cases?: { mae?: number; rmse?: number; mape?: number | null } }>;
    };
    prophet?: { mae?: number; rmse?: number; mape?: number; horizons?: Record<string, any> };
    naive_persistence_baseline?: { mae?: number; rmse?: number; mape?: number };
  };
  comparison_summary?: {
    best_model_by_mae?: string;
    best_model_by_rmse?: string;
  };
  disclaimer?: string;
}

export default function ForecastPanel({
  countryCode,
  countryName,
  pandemicHistory,
  vaccineHistory,
  forecasts,
  onRefreshForecasts,
  token,
  timeWindowDays = 30,
  isLoadingHistory = false,
}: ForecastPanelProps) {
  const [activeTab, setActiveTab] = useState<"OVERVIEW" | "FORECAST" | "VARIANTS">("OVERVIEW");
  const [modelFilter, setModelFilter] = useState<string>("ALL");
  const [isGenerating, setIsGenerating] = useState(false);
  const [genError, setGenError] = useState<string | null>(null);

  // Genomic Mutation / Variant Surveillance route (/api/mutations/{code})
  const {
    data: mutations = [],
    isLoading: isLoadingMutations,
    isError: isErrorMutations,
  } = useQuery<any[]>({
    queryKey: ["mutations", countryCode],
    queryFn: () => fetchEOC<any[]>(`/api/mutations/${countryCode}`, token),
    enabled: Boolean(countryCode),
    retry: 1,
  });

  // ML Forecast Model Evaluation Metrics (MAE / RMSE / MAPE)
  const {
    data: mlEval,
    isLoading: isLoadingEval,
    isError: isErrorEval,
  } = useQuery<EvaluationResponse>({
    queryKey: ["mlEvaluate", countryCode],
    queryFn: () =>
      fetchEOC<EvaluationResponse>(
        `/api/ml/evaluate/${countryCode}?lookback_window=14&horizons=7,14,30`,
        token
      ),
    enabled: Boolean(countryCode) && activeTab === "FORECAST",
    retry: 1,
  });

  const handleGenerateForecast = async () => {
    setGenError(null);
    setIsGenerating(true);
    try {
      await fetchEOC(`/api/forecast/generate/${countryCode}`, token, {
        method: "POST",
      });
      onRefreshForecasts();
    } catch (err: any) {
      setGenError(
        err?.message || "Forecast generation requires Analyst or Administrator credentials."
      );
    } finally {
      setIsGenerating(false);
    }
  };

  // Apply time window filter cleanly to observed history
  const windowedHistory = useMemo(() => {
    if (!pandemicHistory || pandemicHistory.length === 0) return [];
    if (timeWindowDays <= 0 || timeWindowDays >= pandemicHistory.length) return pandemicHistory;
    return pandemicHistory.slice(-timeWindowDays);
  }, [pandemicHistory, timeWindowDays]);

  const latestMetric = windowedHistory[windowedHistory.length - 1] || null;
  const latestVax = vaccineHistory[vaccineHistory.length - 1] || null;
  const transmissionRate = latestMetric?.transmission_rate;

  const availableModels = useMemo(() => {
    const set = new Set<string>();
    (forecasts || []).forEach((f) => {
      if (f.model_name) set.add(String(f.model_name));
    });
    return ["ALL", ...Array.from(set)];
  }, [forecasts]);

  const filteredForecasts = useMemo(() => {
    return (forecasts || []).filter(
      (f) => modelFilter === "ALL" || f.model_name === modelFilter
    );
  }, [forecasts, modelFilter]);

  const forecastChartData = useMemo(() => {
    const recentObs = windowedHistory.slice(-14).map((d) => ({
      date: String(d.date).slice(5),
      observedCases: d.daily_new_cases ?? d.active_cases ?? 0,
      predictedCases: null as number | null,
      confLower: null as number | null,
      confUpper: null as number | null,
    }));

    const futurePred = filteredForecasts.map((f) => ({
      date: String(f.target_date).slice(5),
      observedCases: null as number | null,
      predictedCases: f.predicted_cases ?? 0,
      confLower: f.confidence_lower ?? 0,
      confUpper: f.confidence_upper ?? 0,
    }));

    return [...recentObs, ...futurePred];
  }, [windowedHistory, filteredForecasts]);

  const historyChartData = useMemo(() => {
    return windowedHistory.map((d) => ({
      date: String(d.date).slice(5),
      activeCases: d.active_cases ?? 0,
      dailyNew: d.daily_new_cases ?? 0,
      deaths: d.cumulative_deaths ?? 0,
    }));
  }, [windowedHistory]);

  return (
    <div className="eoc-panel flex flex-col h-[560px] lg:h-[680px] overflow-hidden">
      {/* Header */}
      <div className="px-4 py-3 border-b border-[#1E2E4A] bg-[#0B1526] flex items-center justify-between gap-2 shrink-0">
        <div>
          <div className="flex items-center gap-2">
            <span className="tech-mono text-[11px] font-bold px-1.5 py-0.5 rounded bg-cyan-500/15 border border-cyan-500/30 text-cyan-300">
              {countryCode}
            </span>
            <h3 className="text-sm font-bold text-slate-100 truncate">{countryName}</h3>
          </div>
          <p className="text-[10px] text-slate-400 mt-0.5">
            Country-Level Intelligence, Forecasting & Variant Tracking
          </p>
        </div>

        <span
          className={`text-[10px] font-bold px-2 py-0.5 rounded border uppercase ${
            latestMetric?.threat_level === "CRITICAL"
              ? "bg-rose-500/20 text-rose-300 border-rose-500/40"
              : latestMetric?.threat_level === "HIGH"
              ? "bg-amber-500/20 text-amber-300 border-amber-500/40"
              : "bg-cyan-500/20 text-cyan-300 border-cyan-500/40"
          }`}
        >
          {latestMetric?.threat_level || "MONITORED"}
        </span>
      </div>

      {/* Tabs */}
      <div className="p-2 border-b border-[#1E2E4A] bg-[#060D1A]/80 grid grid-cols-3 gap-1 shrink-0">
        {[
          { id: "OVERVIEW", label: "Country Load", icon: Activity },
          { id: "FORECAST", label: "ML Forecasts", icon: TrendingUp },
          { id: "VARIANTS", label: `Variants (${mutations.length})`, icon: Dna },
        ].map((tab) => {
          const Icon = tab.icon;
          return (
            <button
              key={tab.id}
              type="button"
              onClick={() => setActiveTab(tab.id as any)}
              className={`py-2 px-2 rounded-md text-[11px] font-bold flex items-center justify-center gap-1.5 transition-colors ${
                activeTab === tab.id
                  ? "bg-cyan-500/20 text-cyan-300 border border-cyan-500/40"
                  : "text-slate-400 hover:text-slate-200 hover:bg-[#111E33]"
              }`}
            >
              <Icon className="w-3.5 h-3.5" />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Body */}
      <div className="flex-1 overflow-y-auto p-3.5 flex flex-col gap-3">
        {activeTab === "OVERVIEW" && (
          <>
            {isLoadingHistory ? (
              <div className="flex-1 flex flex-col items-center justify-center gap-2 py-16 text-slate-400">
                <Loader2 className="w-6 h-6 animate-spin text-cyan-400" />
                <span className="text-xs font-mono">Loading epidemiological history...</span>
              </div>
            ) : !latestMetric ? (
              <div className="flex-1 flex flex-col items-center justify-center text-center gap-2 py-16 text-slate-400">
                <Info className="w-7 h-7 text-slate-500" />
                <p className="text-xs font-semibold text-slate-300">No Country Telemetry Available</p>
                <p className="text-[11px] text-slate-500">
                  No epidemiological records stored yet for {countryName}.
                </p>
              </div>
            ) : (
              <>
                {/* Key Country Metrics Grid */}
                <div className="grid grid-cols-2 gap-2.5">
                  <div className="eoc-subcard p-3">
                    <span className="text-[10px] text-slate-400 uppercase block">Active Cases</span>
                    <span className="tech-mono text-lg font-bold text-slate-100">
                      {(latestMetric.active_cases ?? 0).toLocaleString()}
                    </span>
                    <span className="text-[10px] text-slate-400 block mt-0.5">
                      Daily New: {(latestMetric.daily_new_cases ?? 0).toLocaleString()}
                    </span>
                  </div>

                  <div className="eoc-subcard p-3">
                    <span className="text-[10px] text-slate-400 uppercase block">Cumulative Deaths</span>
                    <span className="tech-mono text-lg font-bold text-rose-400">
                      {(latestMetric.cumulative_deaths ?? 0).toLocaleString()}
                    </span>
                    <span className="text-[10px] text-slate-400 block mt-0.5">
                      Daily New: {(latestMetric.daily_new_deaths ?? 0).toLocaleString()}
                    </span>
                  </div>

                  <div className="eoc-subcard p-3">
                    <span className="text-[10px] text-slate-400 uppercase block">
                      Observed Transmission (Rt)
                    </span>
                    <span className="tech-mono text-base font-bold text-amber-300">
                      {transmissionRate !== null && transmissionRate !== undefined
                        ? Number(transmissionRate).toFixed(2)
                        : "N/A"}
                    </span>
                  </div>

                  <div className="eoc-subcard p-3">
                    <span className="text-[10px] text-slate-400 uppercase block">
                      Vaccinated Coverage
                    </span>
                    <span className="tech-mono text-base font-bold text-emerald-400">
                      {latestVax?.population_vaccinated_pct !== undefined
                        ? `${Number(latestVax.population_vaccinated_pct).toFixed(1)}%`
                        : "N/A"}
                    </span>
                  </div>
                </div>

                {/* Observed Epidemic Trajectory Chart */}
                <div className="eoc-subcard p-3 flex flex-col gap-2">
                  <div className="flex items-center justify-between">
                    <span className="text-[11px] font-bold uppercase tracking-wider text-slate-300">
                      Observed Case Trajectory ({historyChartData.length}d window)
                    </span>
                    <span className="tech-mono text-[10px] text-cyan-300">
                      Latest: {latestMetric.date}
                    </span>
                  </div>

                  <div className="h-[230px] w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <ComposedChart data={historyChartData} margin={{ top: 8, right: 8, left: -12, bottom: 0 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#1E2E4A" />
                        <XAxis dataKey="date" tick={{ fill: "#94A3B8", fontSize: 10 }} />
                        <YAxis tick={{ fill: "#94A3B8", fontSize: 10 }} />
                        <Tooltip
                          contentStyle={{
                            backgroundColor: "#0B1526",
                            borderColor: "#1E2E4A",
                            borderRadius: "8px",
                            fontSize: "11px",
                            color: "#F8FAFC",
                          }}
                        />
                        <Bar dataKey="dailyNew" name="Daily New" fill="#06B6D4" opacity={0.45} />
                        <Line
                          type="monotone"
                          dataKey="activeCases"
                          name="Active Cases"
                          stroke="#F59E0B"
                          strokeWidth={2}
                          dot={false}
                        />
                      </ComposedChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              </>
            )}
          </>
        )}

        {activeTab === "FORECAST" && (
          <>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-1.5">
                {availableModels.map((m) => (
                  <button
                    key={m}
                    type="button"
                    onClick={() => setModelFilter(m)}
                    className={`px-2 py-1 rounded text-[10px] font-bold border transition-colors ${
                      modelFilter === m
                        ? "bg-cyan-500/20 border-cyan-500/40 text-cyan-200"
                        : "bg-[#060D1A] border-[#1E2E4A] text-slate-400 hover:text-slate-200"
                    }`}
                  >
                    {m}
                  </button>
                ))}
              </div>

              <button
                type="button"
                onClick={handleGenerateForecast}
                disabled={isGenerating}
                className="px-2.5 py-1.5 rounded bg-cyan-500/20 hover:bg-cyan-500/30 border border-cyan-500/40 text-cyan-200 text-[10px] font-bold flex items-center gap-1.5 disabled:opacity-50"
              >
                {isGenerating ? (
                  <Loader2 className="w-3 h-3 animate-spin" />
                ) : (
                  <RefreshCw className="w-3 h-3" />
                )}
                Run Forecast
              </button>
            </div>

            {genError && (
              <div className="text-[11px] text-amber-200 bg-amber-500/10 border border-amber-500/30 rounded p-2">
                {genError}
              </div>
            )}

            {forecastChartData.length === 0 ? (
              <div className="py-12 text-center text-xs text-slate-400">
                No forecast series stored yet for {countryName}. Trigger Run Forecast if authorized.
              </div>
            ) : (
              <div className="eoc-subcard p-3 flex flex-col gap-2">
                <span className="text-[11px] font-bold uppercase tracking-wider text-slate-300">
                  Observed Cases vs Predicted Forecast & Uncertainty Band
                </span>
                <div className="h-[220px] w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <ComposedChart data={forecastChartData} margin={{ top: 8, right: 8, left: -12, bottom: 0 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1E2E4A" />
                      <XAxis dataKey="date" tick={{ fill: "#94A3B8", fontSize: 10 }} />
                      <YAxis tick={{ fill: "#94A3B8", fontSize: 10 }} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "#0B1526",
                          borderColor: "#1E2E4A",
                          borderRadius: "8px",
                          fontSize: "11px",
                          color: "#F8FAFC",
                        }}
                      />
                      <Area
                        type="monotone"
                        dataKey="confUpper"
                        name="Upper 95% Bound"
                        stroke="none"
                        fill="#F59E0B"
                        fillOpacity={0.14}
                      />
                      <Line
                        type="monotone"
                        dataKey="observedCases"
                        name="Observed Cases"
                        stroke="#06B6D4"
                        strokeWidth={2}
                        dot={false}
                      />
                      <Line
                        type="monotone"
                        dataKey="predictedCases"
                        name="Predicted Cases"
                        stroke="#F59E0B"
                        strokeWidth={2}
                        strokeDasharray="4 4"
                        dot={{ r: 2 }}
                      />
                    </ComposedChart>
                  </ResponsiveContainer>
                </div>
              </div>
            )}

            {/* Backtest Evaluation Metrics */}
            <div className="eoc-subcard p-3 flex flex-col gap-2">
              <div className="flex items-center justify-between">
                <span className="text-[11px] font-bold uppercase tracking-wider text-slate-300">
                  Walk-Forward ML Evaluation (MAE / RMSE / MAPE)
                </span>
                {mlEval?.comparison_summary?.best_model_by_mae && (
                  <span className="text-[10px] font-bold text-emerald-300">
                    Best MAE: {mlEval.comparison_summary.best_model_by_mae}
                  </span>
                )}
              </div>

              {isLoadingEval ? (
                <div className="flex items-center gap-2 text-xs text-slate-400 py-3">
                  <Loader2 className="w-4 h-4 animate-spin text-cyan-400" />
                  Evaluating LSTM vs Prophet vs Persistence baseline...
                </div>
              ) : isErrorEval || !mlEval?.evaluated ? (
                <div className="text-[11px] text-slate-400">
                  Insufficient chronological observations to run walk-forward evaluation for {countryCode}.
                </div>
              ) : (
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-2 text-[10px]">
                  {[
                    { key: "lstm", label: "LSTM Sequence" },
                    { key: "prophet", label: "Prophet" },
                    { key: "naive_persistence_baseline", label: "Baseline" },
                  ].map(({ key, label }) => {
                    const stats = (mlEval.models as any)?.[key];
                    const maeVal = stats?.mae ?? stats?.mean_horizon_mae;
                    const rmseVal = stats?.rmse ?? stats?.mean_horizon_rmse;
                    const mapeVal = stats?.mape ?? stats?.by_horizon?.["7d"]?.cases?.mape;
                    return (
                      <div key={key} className="bg-[#060D1A] border border-[#1E2E4A] rounded p-2">
                        <span className="font-bold text-slate-200 block truncate">{label}</span>
                        <span className="tech-mono text-cyan-300 block mt-1">
                          MAE: {maeVal !== undefined && maeVal !== null ? Number(maeVal).toFixed(1) : "N/A"}
                        </span>
                        <span className="tech-mono text-slate-400 block">
                          RMSE: {rmseVal !== undefined && rmseVal !== null ? Number(rmseVal).toFixed(1) : "N/A"}
                        </span>
                        <span className="tech-mono text-amber-300 block">
                          MAPE: {mapeVal !== undefined && mapeVal !== null ? `${Number(mapeVal).toFixed(1)}%` : "N/A"}
                        </span>
                      </div>
                    );
                  })}
                </div>
              )}

              <div className="text-[10px] text-slate-500 flex items-center gap-1.5 pt-1">
                <ShieldCheck className="w-3.5 h-3.5 text-cyan-400 shrink-0" />
                <span>Forecasts reflect statistical projections, not clinical outcomes.</span>
              </div>
            </div>
          </>
        )}

        {activeTab === "VARIANTS" && (
          <>
            {isLoadingMutations ? (
              <div className="py-12 flex flex-col items-center gap-2 text-slate-400">
                <Loader2 className="w-6 h-6 animate-spin text-amber-400" />
                <span className="text-xs font-mono">Loading genomic variant surveillance...</span>
              </div>
            ) : isErrorMutations ? (
              <div className="p-3 rounded border border-rose-500/30 bg-rose-500/10 text-rose-200 text-xs flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 shrink-0" /> Failed to fetch genomic mutations.
              </div>
            ) : mutations.length === 0 ? (
              <div className="py-12 text-center text-xs text-slate-400">
                No tracked genomic variants recorded for {countryName}.
              </div>
            ) : (
              <div className="flex flex-col gap-2.5">
                {mutations.map((mut) => (
                  <div key={mut.id} className="eoc-subcard p-3 flex flex-col gap-1.5">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-bold text-slate-100">{mut.variant_name}</span>
                      <span className="tech-mono text-[10px] px-1.5 py-0.5 rounded bg-amber-500/15 border border-amber-500/40 text-amber-300">
                        {mut.lineage}
                      </span>
                    </div>
                    <div className="grid grid-cols-3 gap-2 text-[10px] bg-[#060D1A] border border-[#1E2E4A] rounded p-2 tech-mono">
                      <div>
                        <span className="text-slate-500 block font-sans">Transmissibility</span>
                        <span className="text-amber-300 font-bold">
                          +{Number(mut.transmission_increase_pct ?? 0).toFixed(1)}%
                        </span>
                      </div>
                      <div>
                        <span className="text-slate-500 block font-sans">Immune Evasion</span>
                        <span className="text-rose-300 font-bold">
                          {Number(mut.immune_evasion_score ?? 0).toFixed(2)}
                        </span>
                      </div>
                      <div>
                        <span className="text-slate-500 block font-sans">Severity Mult.</span>
                        <span className="text-cyan-300 font-bold">
                          {Number(mut.severity_multiplier ?? 1).toFixed(2)}x
                        </span>
                      </div>
                    </div>
                    <span className="text-[10px] text-slate-400 tech-mono">
                      First Detected: {mut.first_detected_date}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
