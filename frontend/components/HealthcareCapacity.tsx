"use client";

import React, { useMemo } from "react";
import {
  Activity,
  AlertTriangle,
  BedDouble,
  HeartPulse,
  Info,
  Loader2,
  ShieldAlert,
  X,
} from "lucide-react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

interface HealthcareCapacityProps {
  countryCode: string;
  countryName: string;
  totalIcuBeds: number;
  occupiedIcuBeds: number;
  ventilatorUtilizationRate: number;
  ppeSupplyDays: number | null;
  healthcareWorkersInfected: number;
  hospitalStressIndex: number;
  history?: any[];
  isLoading?: boolean;
  isError?: boolean;
  onClose?: () => void;
}

export default function HealthcareCapacity({
  countryCode,
  countryName,
  totalIcuBeds,
  occupiedIcuBeds,
  ventilatorUtilizationRate,
  ppeSupplyDays,
  healthcareWorkersInfected,
  hospitalStressIndex,
  history = [],
  isLoading = false,
  isError = false,
  onClose,
}: HealthcareCapacityProps) {
  const hasCapacityTelemetry = totalIcuBeds > 0 || history.length > 0;

  const icuPct =
    totalIcuBeds > 0 ? Math.min(100, Math.round((occupiedIcuBeds / totalIcuBeds) * 100)) : 0;
  const ventPct = Math.min(100, Math.round((ventilatorUtilizationRate || 0) * 100));

  const stressBadge =
    hospitalStressIndex >= 70
      ? { label: "CRITICAL STRAIN", cls: "bg-rose-500/15 text-rose-300 border-rose-500/40" }
      : hospitalStressIndex >= 40
      ? { label: "ELEVATED LOAD", cls: "bg-amber-500/15 text-amber-300 border-amber-500/40" }
      : { label: "STABLE CAPACITY", cls: "bg-emerald-500/15 text-emerald-300 border-emerald-500/40" };

  const trendData = useMemo(() => {
    return (history || []).slice(-30).map((row) => ({
      date: String(row.date).slice(5),
      stressIndex: Number((row.hospital_stress_index ?? 0).toFixed(1)),
      occupancyPct:
        row.occupancy_rate !== undefined
          ? Number(row.occupancy_rate.toFixed(1))
          : row.total_icu_beds > 0
          ? Number(((row.occupied_icu_beds / row.total_icu_beds) * 100).toFixed(1))
          : 0,
    }));
  }, [history]);

  // 60-cell compact bed matrix
  const matrixCells = 60;
  const occupiedCells = totalIcuBeds > 0 ? Math.round((icuPct / 100) * matrixCells) : 0;

  return (
    <div className="eoc-panel p-4 flex flex-col gap-4">
      {/* Header */}
      <div className="flex items-center justify-between gap-2 border-b border-[#1E2E4A] pb-3">
        <div className="flex items-center gap-2">
          <HeartPulse className="w-4 h-4 text-rose-400" />
          <div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-100">
              Healthcare Capacity Monitor · {countryName} ({countryCode})
            </h3>
            <p className="text-[10px] text-slate-400">
              ICU occupancy, ventilator allocation, PPE reserves, and hospital stress trend
            </p>
          </div>
        </div>
        {onClose && (
          <button
            type="button"
            onClick={onClose}
            aria-label="Close healthcare panel"
            className="p-1.5 rounded bg-[#060D1A] border border-[#1E2E4A] text-slate-400 hover:text-slate-100"
          >
            <X className="w-4 h-4" />
          </button>
        )}
      </div>

      {isLoading ? (
        <div className="py-12 flex flex-col items-center gap-2 text-slate-400">
          <Loader2 className="w-6 h-6 animate-spin text-cyan-400" />
          <span className="text-xs font-mono">Loading hospital capacity records...</span>
        </div>
      ) : isError ? (
        <div className="p-4 rounded border border-rose-500/30 bg-rose-500/10 text-rose-200 text-xs flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          Unable to retrieve healthcare capacity metrics from backend API.
        </div>
      ) : !hasCapacityTelemetry ? (
        <div className="py-12 flex flex-col items-center justify-center text-center gap-2 text-slate-400">
          <Info className="w-7 h-7 text-slate-500" />
          <p className="text-xs font-semibold text-slate-200">
            No Hospital Capacity Telemetry Stored for {countryName}
          </p>
          <p className="text-[11px] text-slate-500 max-w-md">
            ICU bed counts and ventilator utilization are only shown when reported in the database.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
          {/* Left KPI + Matrix */}
          <div className="lg:col-span-5 flex flex-col gap-3">
            <div className="grid grid-cols-2 gap-2.5">
              <div className="eoc-subcard p-3">
                <span className="text-[10px] text-slate-400 uppercase flex items-center gap-1">
                  <BedDouble className="w-3 h-3 text-cyan-400" /> ICU Occupancy
                </span>
                <span className="tech-mono text-lg font-bold text-slate-100 mt-1 block">
                  {icuPct}%
                </span>
                <span className="tech-mono text-[10px] text-slate-400">
                  {occupiedIcuBeds.toLocaleString()} / {totalIcuBeds.toLocaleString()} beds
                </span>
              </div>

              <div className="eoc-subcard p-3">
                <span className="text-[10px] text-slate-400 uppercase flex items-center gap-1">
                  <Activity className="w-3 h-3 text-amber-400" /> Ventilators
                </span>
                <span className="tech-mono text-lg font-bold text-amber-300 mt-1 block">
                  {ventPct}%
                </span>
                <span className="text-[10px] text-slate-400">Active utilization</span>
              </div>
            </div>

            {/* ICU Bed Matrix */}
            <div className="eoc-subcard p-3 flex flex-col gap-2">
              <div className="flex items-center justify-between text-[10px]">
                <span className="font-bold uppercase tracking-wider text-slate-300">
                  ICU Bed Matrix
                </span>
                <span
                  className={`text-[9px] font-bold px-1.5 py-0.5 rounded border uppercase ${stressBadge.cls}`}
                >
                  {stressBadge.label} ({hospitalStressIndex.toFixed(1)}/100)
                </span>
              </div>

              <div className="grid grid-cols-12 gap-1">
                {Array.from({ length: matrixCells }).map((_, idx) => {
                  const active = idx < occupiedCells;
                  return (
                    <div
                      key={idx}
                      className={`h-2.5 rounded-sm ${
                        active
                          ? icuPct >= 80
                            ? "bg-rose-500"
                            : "bg-cyan-400"
                          : "bg-[#111E33] border border-[#1E2E4A]"
                      }`}
                    />
                  );
                })}
              </div>
            </div>

            {/* PPE & Staff */}
            <div className="grid grid-cols-2 gap-2.5 text-[11px]">
              <div className="eoc-subcard p-2.5 flex flex-col gap-0.5">
                <span className="text-[10px] text-slate-400">PPE Stockpile Reserve</span>
                <span
                  className={`tech-mono font-bold ${
                    ppeSupplyDays !== null && ppeSupplyDays < 15 ? "text-rose-400" : "text-emerald-300"
                  }`}
                >
                  {ppeSupplyDays !== null ? `${ppeSupplyDays} Days` : "Not Reported"}
                </span>
              </div>
              <div className="eoc-subcard p-2.5 flex flex-col gap-0.5">
                <span className="text-[10px] text-slate-400 flex items-center gap-1">
                  <ShieldAlert className="w-3 h-3 text-amber-400" /> Staff Infections
                </span>
                <span className="tech-mono font-bold text-slate-100">
                  {healthcareWorkersInfected.toLocaleString()}
                </span>
              </div>
            </div>
          </div>

          {/* Right Historical Stress & Occupancy Trend */}
          <div className="lg:col-span-7 eoc-subcard p-3 flex flex-col gap-2">
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-bold uppercase tracking-wider text-slate-300">
                Hospital Stress Index & ICU Occupancy Trend
              </span>
              <span className="tech-mono text-[10px] text-slate-400">
                {trendData.length} observations
              </span>
            </div>

            {trendData.length === 0 ? (
              <div className="flex-1 flex items-center justify-center text-xs text-slate-500 py-14">
                No historical healthcare snapshots available for charting.
              </div>
            ) : (
              <div className="h-[220px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={trendData} margin={{ top: 8, right: 8, left: -12, bottom: 0 }}>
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
                      dataKey="stressIndex"
                      name="Stress Index"
                      stroke="#F43F5E"
                      fill="#F43F5E"
                      fillOpacity={0.2}
                    />
                    <Area
                      type="monotone"
                      dataKey="occupancyPct"
                      name="ICU Occupancy %"
                      stroke="#06B6D4"
                      fill="#06B6D4"
                      fillOpacity={0.18}
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
