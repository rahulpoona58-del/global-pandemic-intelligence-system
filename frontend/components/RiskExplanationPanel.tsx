"use client";

import React from "react";
import { useQuery } from "@tanstack/react-query";
import {
  AlertTriangle,
  BarChart3,
  CheckCircle2,
  Loader2,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { fetchEOC, type RiskExplanationResponse, type RiskScoreRecord } from "@/lib/api";

interface RiskExplanationPanelProps {
  selectedCountryCode: string;
  selectedCountryName: string;
  riskScores: RiskScoreRecord[];
  onCountrySelect: (code: string) => void;
  token: string;
}

export default function RiskExplanationPanel({
  selectedCountryCode,
  selectedCountryName,
  riskScores,
  onCountrySelect,
  token,
}: RiskExplanationPanelProps) {
  const {
    data: explanation,
    isLoading,
    isError,
    error,
    refetch,
  } = useQuery<RiskExplanationResponse>({
    queryKey: ["riskExplain", selectedCountryCode],
    queryFn: () => fetchEOC<RiskExplanationResponse>(`/api/risk/explain/${selectedCountryCode}`, token),
    enabled: Boolean(selectedCountryCode),
    retry: 1,
  });

  const sortedRankings = [...riskScores]
    .sort((a, b) => b.overall_risk_score - a.overall_risk_score)
    .slice(0, 6);

  const observed = explanation?.observed_risk_assessment;
  const factors = observed?.factors || [];

  const chartData = factors.map((f) => ({
    name: f.factor.replace(/_/g, " ").slice(0, 18),
    contribution: Number(f.weighted_contribution.toFixed(1)),
    subScore: Number(f.sub_score.toFixed(1)),
    origin: f.data_origin,
  }));

  const getScoreColor = (score: number) => {
    if (score >= 75) return "text-rose-400";
    if (score >= 55) return "text-amber-400";
    if (score >= 35) return "text-cyan-400";
    return "text-emerald-400";
  };

  return (
    <div className="eoc-panel p-4 flex flex-col gap-4">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#1E2E4A] pb-3">
        <div className="flex items-center gap-2">
          <ShieldAlert className="w-4 h-4 text-amber-400" />
          <div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-100">
              Transparent Risk Assessment · {selectedCountryName}
            </h3>
            <p className="text-[10px] text-slate-400">
              Weighted factor attribution distinguishing observed telemetry from model forecasts
            </p>
          </div>
        </div>
        {observed && (
          <div className="flex items-center gap-2">
            <span className="text-[10px] px-2 py-0.5 rounded bg-[#060D1A] border border-[#1E2E4A] text-slate-300 tech-mono">
              {observed.data_classification}
            </span>
            <span className={`tech-mono text-base font-extrabold ${getScoreColor(observed.composite_risk_score)}`}>
              {observed.composite_risk_score.toFixed(1)}/100
            </span>
          </div>
        )}
      </div>

      {isLoading ? (
        <div className="py-12 flex flex-col items-center justify-center gap-2 text-slate-400">
          <Loader2 className="w-6 h-6 animate-spin text-cyan-400" />
          <span className="text-xs font-mono">Calculating factor attribution...</span>
        </div>
      ) : isError ? (
        <div className="p-4 rounded-lg border border-rose-500/30 bg-rose-500/10 text-rose-200 text-xs flex items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 text-rose-400 shrink-0" />
            <span>{(error as Error)?.message || "Unable to load risk factor breakdown."}</span>
          </div>
          <button
            type="button"
            onClick={() => refetch()}
            className="px-2.5 py-1 rounded bg-rose-500/20 border border-rose-500/40 text-rose-100 font-bold text-[10px]"
          >
            Retry
          </button>
        </div>
      ) : !observed ? (
        <div className="py-8 text-center text-xs text-slate-400">
          No risk attribution record available for {selectedCountryCode}.
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
          {/* Weighted Factor Contribution Chart + Subscores */}
          <div className="lg:col-span-7 flex flex-col gap-3">
            <div className="eoc-subcard p-3">
              <div className="flex items-center justify-between mb-2">
                <span className="text-[11px] font-bold uppercase tracking-wider text-slate-300 flex items-center gap-1.5">
                  <BarChart3 className="w-3.5 h-3.5 text-cyan-400" /> Weighted Contribution by Factor
                </span>
                <span className="tech-mono text-[10px] text-slate-400">
                  Obs Date: {observed.observation_date}
                </span>
              </div>

              <div className="h-[190px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData} layout="vertical" margin={{ top: 4, right: 16, left: 10, bottom: 4 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1E2E4A" horizontal={false} />
                    <XAxis type="number" tick={{ fill: "#94A3B8", fontSize: 10 }} />
                    <YAxis
                      type="category"
                      dataKey="name"
                      width={125}
                      tick={{ fill: "#CBD5E1", fontSize: 10 }}
                    />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#0B1526",
                        borderColor: "#1E2E4A",
                        borderRadius: "8px",
                        fontSize: "11px",
                        color: "#F8FAFC",
                      }}
                    />
                    <Bar dataKey="contribution" radius={[0, 4, 4, 0]}>
                      {chartData.map((entry, idx) => (
                        <Cell
                          key={idx}
                          fill={entry.origin === "OBSERVED" ? "#06B6D4" : "#F59E0B"}
                        />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <p className="text-[10px] text-slate-400 mt-1 tech-mono">{observed.formula}</p>
            </div>

            {/* Individual Factors List */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              {factors.map((f) => (
                <div key={f.factor} className="eoc-subcard p-2.5 flex flex-col gap-1">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-[11px] font-bold text-slate-200 truncate">{f.factor}</span>
                    <span
                      className={`text-[9px] font-bold px-1.5 py-0.5 rounded border ${
                        f.data_origin === "OBSERVED"
                          ? "bg-emerald-500/15 text-emerald-300 border-emerald-500/40"
                          : "bg-amber-500/15 text-amber-300 border-amber-500/40"
                      }`}
                    >
                      {f.data_origin}
                    </span>
                  </div>
                  <div className="flex items-center justify-between text-[10px] tech-mono text-slate-300 gap-2">
                    <span className="truncate">
                      Raw:{" "}
                      {f.raw_value && typeof f.raw_value === "object"
                        ? Object.entries(f.raw_value)
                            .map(([k, v]) => `${k.replace(/_/g, " ")}=${v ?? "N/A"}`)
                            .join(", ")
                        : String(f.raw_value ?? "N/A")}
                    </span>
                    <span className="shrink-0">+{f.weighted_contribution.toFixed(1)} pts ({Math.round(f.weight * 100)}%)</span>
                  </div>
                  <p className="text-[10px] text-slate-400 line-clamp-2">{f.description}</p>
                </div>
              ))}
            </div>
          </div>

          {/* Right Column: Global Rankings & Forecast Separation */}
          <div className="lg:col-span-5 flex flex-col gap-3">
            <div className="eoc-subcard p-3 flex flex-col gap-2">
              <span className="text-[11px] font-bold uppercase tracking-wider text-slate-300">
                Top Composite Risk Sectors
              </span>
              {sortedRankings.length === 0 ? (
                <span className="text-xs text-slate-500">No global risk scores available.</span>
              ) : (
                <div className="flex flex-col gap-1.5">
                  {sortedRankings.map((row) => (
                    <button
                      key={row.country_code}
                      type="button"
                      onClick={() => onCountrySelect(row.country_code)}
                      className={`w-full flex items-center justify-between px-2.5 py-1.5 rounded border text-left transition-colors ${
                        row.country_code === selectedCountryCode
                          ? "bg-cyan-500/15 border-cyan-500/40"
                          : "bg-[#060D1A] border-[#1E2E4A] hover:border-slate-600"
                      }`}
                    >
                      <div className="flex items-center gap-2">
                        <span className="tech-mono text-[10px] font-bold text-cyan-300 w-8">
                          {row.country_code}
                        </span>
                        <span className="text-xs font-medium text-slate-200">{row.country_name}</span>
                      </div>
                      <span className={`tech-mono text-xs font-bold ${getScoreColor(row.overall_risk_score)}`}>
                        {row.overall_risk_score.toFixed(1)}
                      </span>
                    </button>
                  ))}
                </div>
              )}
            </div>

            {explanation?.predicted_forecast_outlook && (
              <div className="eoc-subcard p-3 flex flex-col gap-1.5 border-amber-500/30">
                <div className="flex items-center justify-between">
                  <span className="text-[10px] font-bold uppercase tracking-wider text-amber-300">
                    Model Forecast Outlook (Unobserved)
                  </span>
                  <span className="text-[9px] tech-mono text-slate-400">
                    {explanation.predicted_forecast_outlook.horizons.length} horizons
                  </span>
                </div>
                <p className="text-[10px] text-slate-400">
                  {explanation.predicted_forecast_outlook.note}
                </p>
              </div>
            )}

            <div className="bg-[#060D1A] border border-[#1E2E4A] rounded-lg p-2.5 text-[10px] text-slate-400 flex items-start gap-2">
              {explanation?.medically_validated ? (
                <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0 mt-0.5" />
              ) : (
                <ShieldCheck className="w-3.5 h-3.5 text-cyan-400 shrink-0 mt-0.5" />
              )}
              <span>
                {explanation?.disclaimer ||
                  "Operational intelligence index only; not clinically validated medical advice."}
              </span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
