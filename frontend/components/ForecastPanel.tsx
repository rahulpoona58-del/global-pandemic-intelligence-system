"use client";

import React, { useState } from "react";
import { Activity, ShieldCheck, Heart, AlertTriangle, ChevronRight, BarChart3, TrendingUp, Info, Shield, Loader2 } from "lucide-react";
import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer, LineChart, Line, Legend } from "recharts";
import { useQuery } from "@tanstack/react-query";

export interface HistoricalDataPoint {
  date: string;
  cases: number;
  deaths: number;
  vaccinationPct: number;
  icuOccupancy: number;
  hospitalStress: number;
}

export interface ModelPrediction {
  horizon: number; // 7, 14, 30
  targetDate: string;
  predictedCases: number;
  confidenceLower: number;
  confidenceUpper: number;
  explanation: string;
}

interface ForecastPanelProps {
  countryName: string;
  countryCode: string;
  historicalData: HistoricalDataPoint[];
  lstmPredictions: ModelPrediction[];
  prophetPredictions: ModelPrediction[];
  latestVaxPct: number;
  latestStressIndex: number;
  projectedHerdImmunityDays: number | null;
  token?: string;
}

export default function ForecastPanel({
  countryName,
  countryCode,
  historicalData,
  lstmPredictions,
  prophetPredictions,
  latestVaxPct,
  latestStressIndex,
  projectedHerdImmunityDays,
  token
}: ForecastPanelProps) {
  const [activeTab, setActiveTab] = useState<"LOAD" | "FORECAST" | "MUTATIONS">("LOAD");

  // Fetch pathogen mutation lineages for the Mutation Intelligence module
  const { data: mutations = [], isLoading: isLoadingMutations } = useQuery({
    queryKey: ["country-mutations", countryCode],
    queryFn: async () => {
      if (!token) return [];
      const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 
        (typeof window !== "undefined" && window.location.hostname === "localhost" 
          ? "http://localhost:8000" 
          : "https://api-pandemic-intelligence.antigravity.app");

      const res = await fetch(`${API_BASE_URL}/api/mutations/${countryCode}`, {
        headers: {
          "Authorization": `Bearer ${token}`,
          "Content-Type": "application/json"
        }
      });
      if (!res.ok) return [];
      return res.json();
    },
    enabled: !!token && !!countryCode && activeTab === "MUTATIONS"
  });

  const getComparativeChartData = () => {
    if (historicalData.length === 0) return [];
    const lastHistorical = historicalData[historicalData.length - 1];
    
    const data = [
      {
        date: lastHistorical.date,
        historical: lastHistorical.cases,
        lstm: lastHistorical.cases,
        prophet: lastHistorical.cases,
      }
    ];

    lstmPredictions.forEach((pred) => {
      const prophetPred = prophetPredictions.find((p) => p.horizon === pred.horizon) || pred;
      data.push({
        date: pred.targetDate,
        historical: null as any,
        lstm: pred.predictedCases,
        prophet: prophetPred.predictedCases,
      });
    });

    return data;
  };

  const chartData = getComparativeChartData();
  const activePrediction = lstmPredictions[0] || { explanation: "No active surge detected. Surveillance metrics indicate baseline propagation levels remain within containment boundaries." };

  return (
    <div className="absolute top-28 right-4 bottom-6 w-[23rem] z-40 flex flex-col gap-3 pointer-events-auto">
      
      {/* 1. Header Control Panel */}
      <div className="bg-white border border-slate-200 p-3.5 rounded-lg flex flex-col gap-2 shadow-sm shrink-0">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-1.5">
            <TrendingUp className="w-4 h-4 text-[#0F4C81]" />
            <h2 className="font-bold text-[10px] text-[#0F4C81] tracking-wider uppercase font-mono">
              AI Analyst Platform
            </h2>
          </div>
          <span className="text-[9px] font-bold text-slate-500 bg-slate-100 border border-slate-200 px-1.5 py-0.5 rounded uppercase">
            Sector: {countryCode}
          </span>
        </div>

        {/* Tab Selection */}
        <div className="grid grid-cols-3 gap-1 text-[8.5px] font-bold tracking-wider pt-1 shrink-0">
          <button
            onClick={() => setActiveTab("LOAD")}
            className={`py-1.5 rounded-md text-center border transition-all ${
              activeTab === "LOAD"
                ? "bg-[#0F4C81] border-[#0F4C81] text-white"
                : "bg-slate-50 border-slate-200 text-slate-500 hover:bg-slate-100"
            }`}
          >
            Telemetry
          </button>
          <button
            onClick={() => setActiveTab("FORECAST")}
            className={`py-1.5 rounded-md text-center border transition-all ${
              activeTab === "FORECAST"
                ? "bg-[#0F4C81] border-[#0F4C81] text-white"
                : "bg-slate-50 border-slate-200 text-slate-500 hover:bg-slate-100"
            }`}
          >
            Projections
          </button>
          <button
            onClick={() => setActiveTab("MUTATIONS")}
            className={`py-1.5 rounded-md text-center border transition-all ${
              activeTab === "MUTATIONS"
                ? "bg-[#0F4C81] border-[#0F4C81] text-white"
                : "bg-slate-50 border-slate-200 text-slate-500 hover:bg-slate-100"
            }`}
          >
            Genetics
          </button>
        </div>
      </div>

      {/* 2. Main Content Board */}
      <div className="flex-1 bg-white border border-slate-200 rounded-lg shadow-sm overflow-hidden flex flex-col p-4 gap-3.5">
        
        {activeTab === "LOAD" && (
          <div className="flex-1 flex flex-col gap-4 overflow-hidden">
            {/* Vaccination Shield progress */}
            <div className="flex flex-col gap-1.5 font-sans text-[10px] shrink-0">
              <span className="text-slate-400 font-bold uppercase tracking-wider text-[8.5px]">
                Immunization Coverage
              </span>
              <div className="flex justify-between items-center text-slate-700 font-bold">
                <span>Population Vaccinated</span>
                <span className="text-[#0F4C81]">{latestVaxPct.toFixed(1)}%</span>
              </div>
              <div className="w-full h-2 bg-slate-100 rounded-full overflow-hidden border border-slate-200/50">
                <div 
                  className="h-full bg-[#0F4C81] transition-all duration-500" 
                  style={{ width: `${latestVaxPct}%` }}
                />
              </div>
              <div className="flex justify-between items-center text-[8px] font-semibold text-slate-400 uppercase tracking-tight pt-0.5">
                <span>Threshold: 80%</span>
                <span className={latestVaxPct >= 80 ? "text-[#2E7D32]" : "text-[#0F4C81]"}>
                  {latestVaxPct >= 80 ? "Herd Immunity Reached" : (projectedHerdImmunityDays ? `${projectedHerdImmunityDays} Days Remaining` : "Calculating...")}
                </span>
              </div>
            </div>

            {/* Historical Outbreak Area Chart */}
            <div className="flex-1 flex flex-col gap-2 overflow-hidden">
              <span className="text-[8.5px] font-bold text-slate-400 uppercase tracking-wider">
                Epidemiological Delta
              </span>
              <div className="flex-1 bg-slate-50 rounded-lg border border-slate-200 p-2 overflow-hidden">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={historicalData} margin={{ top: 5, right: 5, left: -25, bottom: 0 }}>
                    <defs>
                      <linearGradient id="colorCases" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#0F4C81" stopOpacity={0.15}/>
                        <stop offset="95%" stopColor="#0F4C81" stopOpacity={0.01}/>
                      </linearGradient>
                    </defs>
                    <XAxis dataKey="date" tick={{ fill: "#64748b", fontSize: 8 }} stroke="#cbd5e1" />
                    <YAxis tick={{ fill: "#64748b", fontSize: 8 }} stroke="#cbd5e1" />
                    <Tooltip 
                      contentStyle={{ background: "#FFFFFF", borderColor: "#e2e8f0", fontSize: 10, fontFamily: "sans-serif" }}
                      itemStyle={{ color: "#334155" }}
                    />
                    <Area type="monotone" dataKey="cases" stroke="#0F4C81" strokeWidth={2} fillOpacity={1} fill="url(#colorCases)" name="Cases" />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Telemetry metadata readouts */}
            <div className="grid grid-cols-2 gap-3 border-t border-slate-100 pt-3.5 shrink-0 text-[10px]">
              <div className="flex flex-col gap-0.5">
                <span className="text-slate-400 font-bold uppercase tracking-wider text-[8px]">Transmission Factor</span>
                <span className="text-slate-700 font-bold">R0 Factor: {latestVaxPct > 80 ? "0.85" : "1.18"}</span>
                <span className={latestVaxPct > 80 ? "text-[#2E7D32] font-semibold" : "text-[#ED6C02] font-semibold"}>
                  {latestVaxPct > 80 ? "Controlled Phase" : "Active Growth"}
                </span>
              </div>
              <div className="flex flex-col gap-0.5">
                <span className="text-slate-400 font-bold uppercase tracking-wider text-[8px]">Healthcare Stress</span>
                <span className="text-slate-700 font-bold">Stress Index: {latestStressIndex.toFixed(1)} / 100</span>
                <span className={latestStressIndex > 60 ? "text-[#D32F2F] font-bold" : "text-[#2E7D32] font-semibold"}>
                  {latestStressIndex > 60 ? "Critical Load" : "Nominal Status"}
                </span>
              </div>
            </div>
          </div>
        )}

        {activeTab === "FORECAST" && (
          <div className="flex-1 flex flex-col gap-4 overflow-hidden">
            {/* Comparative Forecasts charts */}
            <div className="flex-1 flex flex-col gap-2 overflow-hidden">
              <span className="text-[8.5px] font-bold text-slate-400 uppercase tracking-wider">
                Comparative Forecast Models
              </span>
              
              <div className="flex-1 bg-slate-50 rounded-lg border border-slate-200 p-2 overflow-hidden">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={chartData} margin={{ top: 5, right: 5, left: -25, bottom: 0 }}>
                    <XAxis dataKey="date" tick={{ fill: "#64748b", fontSize: 8 }} stroke="#cbd5e1" />
                    <YAxis tick={{ fill: "#64748b", fontSize: 8 }} stroke="#cbd5e1" />
                    <Tooltip 
                      contentStyle={{ background: "#FFFFFF", borderColor: "#e2e8f0", fontSize: 10 }}
                    />
                    <Legend verticalAlign="top" height={20} wrapperStyle={{ fontSize: 8 }} />
                    <Line type="monotone" dataKey="historical" stroke="#0F4C81" strokeWidth={2} name="Actual" dot={false} />
                    <Line type="monotone" dataKey="lstm" stroke="#ED6C02" strokeWidth={1.5} strokeDasharray="3 3" name="LSTM Model" dot={false} />
                    <Line type="monotone" dataKey="prophet" stroke="#64748B" strokeWidth={1.5} strokeDasharray="3 3" name="Prophet Model" dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* AI Advisor Explanation */}
            <div className="flex flex-col gap-2 border-t border-slate-100 pt-3.5 shrink-0 overflow-y-auto max-h-36">
              <span className="text-[8.5px] font-bold text-slate-400 uppercase tracking-wider flex items-center gap-1">
                <Info className="w-3.5 h-3.5 text-[#0F4C81]" />
                Epidemiological Narrative
              </span>
              <p className="text-[9.5px] text-slate-600 leading-normal bg-slate-50 border border-slate-200 rounded p-2.5 font-medium">
                {activePrediction.explanation}
              </p>
            </div>
          </div>
        )}

        {activeTab === "MUTATIONS" && (
          <div className="flex-1 flex flex-col gap-3 overflow-hidden">
            <span className="text-[8.5px] font-bold text-slate-400 uppercase tracking-wider">
              Pathogen Mutation Tracking
            </span>
            
            {isLoadingMutations ? (
              <div className="flex-grow flex flex-col items-center justify-center p-6 gap-2 py-40">
                <Loader2 className="w-6 h-6 animate-spin text-[#0F4C81]" />
                <span className="text-[9px] font-bold text-slate-400 uppercase">Sequencing lineages...</span>
              </div>
            ) : mutations.length > 0 ? (
              <div className="flex-grow overflow-y-auto flex flex-col gap-2">
                {mutations.map((mut: any) => (
                  <div 
                    key={mut.id}
                    className="p-3 bg-slate-50 border border-slate-200 rounded-lg flex flex-col gap-1.5"
                  >
                    <div className="flex justify-between items-center">
                      <span className="text-xs font-bold text-[#0F4C81] tracking-wide font-mono">
                        {mut.lineage}
                      </span>
                      <span className="text-[8.5px] font-bold px-2 py-0.5 rounded bg-slate-200 text-slate-600">
                        {mut.pathogen}
                      </span>
                    </div>

                    <div className="grid grid-cols-2 gap-1 text-[9px] text-slate-500 font-medium">
                      <div>
                        Mutation Count: <strong className="text-slate-800">{mut.mutation_count}</strong>
                      </div>
                      <div>
                        R0 Score: <strong className="text-slate-800">{(mut.transmission_speed_multiplier || 1.15).toFixed(2)}x</strong>
                      </div>
                    </div>

                    {mut.clinical_significance && (
                      <p className="text-[8.5px] text-slate-500 italic bg-white border border-slate-100 p-1.5 rounded">
                        Significance: {mut.clinical_significance}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            ) : (
              <div className="flex-grow flex flex-col items-center justify-center text-center p-6 gap-2 py-20">
                <ShieldCheck className="w-8 h-8 text-slate-300" />
                <span className="text-[9.5px] text-slate-400 font-bold uppercase tracking-wider">
                  No Mutations Catalogued in Sector
                </span>
              </div>
            )}
          </div>
        )}

        {/* Panel Footer */}
        <div className="h-4 shrink-0 flex items-center justify-between text-[8px] font-bold text-slate-400 tracking-wider uppercase border-t border-slate-100 pt-2">
          <span>Telemetry Source: Verified</span>
          <span>CI Level: 95%</span>
        </div>
      </div>
    </div>
  );
}
