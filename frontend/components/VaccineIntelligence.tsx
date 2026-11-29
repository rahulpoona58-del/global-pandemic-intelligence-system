"use client";

import React, { useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import { Info, Loader2, ShieldCheck, Syringe, Users, X } from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { fetchEOC, type CountryRecord } from "@/lib/api";

interface VaccineIntelligenceProps {
  countryCode: string;
  countryName: string;
  vaccineHistory: any[];
  countries?: CountryRecord[];
  token: string;
  isLoading?: boolean;
  onClose?: () => void;
}

export default function VaccineIntelligence({
  countryCode,
  countryName,
  vaccineHistory,
  countries = [],
  token,
  isLoading = false,
  onClose,
}: VaccineIntelligenceProps) {
  // Fetch live vaccine coverage snapshots for top comparison countries (strictly real backend records)
  const comparisonCodes = useMemo(() => {
    const codes = [countryCode, ...countries.map((c) => c.code)];
    return Array.from(new Set(codes.filter(Boolean))).slice(0, 6);
  }, [countryCode, countries]);

  const { data: comparisonRows = [], isLoading: isLoadingCompare } = useQuery({
    queryKey: ["vaccineComparison", comparisonCodes.join(",")],
    queryFn: async () => {
      const results = await Promise.all(
        comparisonCodes.map(async (code) => {
          try {
            const rows = await fetchEOC<any[]>(`/api/vaccines/country/${code}?limit=50`, token);
            const latest = rows[rows.length - 1];
            if (!latest) return null;
            return {
              code,
              coveragePct: Number((latest.population_vaccinated_pct ?? 0).toFixed(1)),
              doses: Number(latest.doses_administered ?? 0),
            };
          } catch {
            return null;
          }
        })
      );
      return results.filter(Boolean) as Array<{ code: string; coveragePct: number; doses: number }>;
    },
    enabled: comparisonCodes.length > 0,
    staleTime: 60000,
  });

  const latest = vaccineHistory[vaccineHistory.length - 1] || null;

  const trajectoryData = useMemo(() => {
    return (vaccineHistory || []).slice(-30).map((v) => ({
      date: String(v.date).slice(5),
      coveragePct: Number((v.population_vaccinated_pct ?? 0).toFixed(1)),
      fullyVaccinated: v.people_fully_vaccinated ?? 0,
    }));
  }, [vaccineHistory]);

  return (
    <div className="eoc-panel p-4 flex flex-col gap-4">
      {/* Header */}
      <div className="flex items-center justify-between gap-2 border-b border-[#1E2E4A] pb-3">
        <div className="flex items-center gap-2">
          <Syringe className="w-4 h-4 text-emerald-400" />
          <div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-100">
              Vaccine Intelligence Monitor · {countryName} ({countryCode})
            </h3>
            <p className="text-[10px] text-slate-400">
              Observed immunization rollout, population coverage, and cross-country comparison
            </p>
          </div>
        </div>
        {onClose && (
          <button
            type="button"
            onClick={onClose}
            aria-label="Close vaccine intelligence panel"
            className="p-1.5 rounded bg-[#060D1A] border border-[#1E2E4A] text-slate-400 hover:text-slate-100"
          >
            <X className="w-4 h-4" />
          </button>
        )}
      </div>

      {isLoading ? (
        <div className="py-12 flex flex-col items-center gap-2 text-slate-400">
          <Loader2 className="w-6 h-6 animate-spin text-emerald-400" />
          <span className="text-xs font-mono">Loading immunization telemetry...</span>
        </div>
      ) : !latest ? (
        <div className="py-12 flex flex-col items-center justify-center text-center gap-2 text-slate-400">
          <Info className="w-7 h-7 text-slate-500" />
          <p className="text-xs font-semibold text-slate-200">
            No Vaccination Records Stored for {countryName}
          </p>
          <p className="text-[11px] text-slate-500 max-w-md">
            Vaccination metrics are populated directly from ingested OWID/WHO immunization feeds without fabrication.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
          {/* KPI Summary + Progress */}
          <div className="lg:col-span-4 flex flex-col gap-3">
            <div className="eoc-subcard p-3 flex flex-col gap-2">
              <span className="text-[10px] text-slate-400 uppercase flex items-center gap-1">
                <Users className="w-3.5 h-3.5 text-emerald-400" /> Population Coverage
              </span>
              <span className="tech-mono text-2xl font-extrabold text-emerald-400">
                {Number(latest.population_vaccinated_pct ?? 0).toFixed(1)}%
              </span>
              <div className="w-full h-2 bg-[#060D1A] border border-[#1E2E4A] rounded-full overflow-hidden">
                <div
                  className="h-full bg-emerald-400 transition-all"
                  style={{ width: `${Math.min(100, Number(latest.population_vaccinated_pct ?? 0))}%` }}
                />
              </div>
              <span className="text-[10px] text-slate-400 tech-mono">
                Obs Date: {latest.date}
              </span>
            </div>

            <div className="grid grid-cols-2 gap-2.5">
              <div className="eoc-subcard p-2.5">
                <span className="text-[10px] text-slate-400 block">Doses Administered</span>
                <span className="tech-mono text-sm font-bold text-slate-100">
                  {Number(latest.doses_administered ?? 0).toLocaleString()}
                </span>
              </div>
              <div className="eoc-subcard p-2.5">
                <span className="text-[10px] text-slate-400 block">Fully Vaccinated</span>
                <span className="tech-mono text-sm font-bold text-cyan-300">
                  {Number(latest.people_fully_vaccinated ?? 0).toLocaleString()}
                </span>
              </div>
            </div>

            <div className="eoc-subcard p-2.5 flex items-center justify-between text-[11px]">
              <span className="text-slate-400 flex items-center gap-1.5">
                <ShieldCheck className="w-3.5 h-3.5 text-cyan-400" /> Herd Threshold Target
              </span>
              <span className="tech-mono font-bold text-slate-200">
                {latest.projected_herd_immunity_date || "Insufficient Velocity"}
              </span>
            </div>
          </div>

          {/* Middle: Immunization Trend */}
          <div className="lg:col-span-4 eoc-subcard p-3 flex flex-col gap-2">
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-300">
              Vaccination Rollout Trend (%)
            </span>
            <div className="h-[200px] w-full">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={trajectoryData} margin={{ top: 8, right: 8, left: -16, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1E2E4A" />
                  <XAxis dataKey="date" tick={{ fill: "#94A3B8", fontSize: 10 }} />
                  <YAxis domain={[0, 100]} tick={{ fill: "#94A3B8", fontSize: 10 }} />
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
                    dataKey="coveragePct"
                    name="Vaccinated %"
                    stroke="#10B981"
                    fill="#10B981"
                    fillOpacity={0.22}
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Right: Live Multi-Country Comparison */}
          <div className="lg:col-span-4 eoc-subcard p-3 flex flex-col gap-2">
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-300">
              Cross-Country Coverage Comparison
            </span>
            {isLoadingCompare ? (
              <div className="flex-1 flex items-center justify-center text-xs text-slate-400">
                Loading country benchmarks...
              </div>
            ) : comparisonRows.length === 0 ? (
              <div className="flex-1 flex items-center justify-center text-xs text-slate-500">
                No comparative vaccination records available.
              </div>
            ) : (
              <div className="h-[200px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={comparisonRows} margin={{ top: 8, right: 8, left: -16, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1E2E4A" />
                    <XAxis dataKey="code" tick={{ fill: "#CBD5E1", fontSize: 10 }} />
                    <YAxis domain={[0, 100]} tick={{ fill: "#94A3B8", fontSize: 10 }} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#0B1526",
                        borderColor: "#1E2E4A",
                        borderRadius: "8px",
                        fontSize: "11px",
                        color: "#F8FAFC",
                      }}
                    />
                    <Bar dataKey="coveragePct" name="Coverage %" fill="#06B6D4" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
