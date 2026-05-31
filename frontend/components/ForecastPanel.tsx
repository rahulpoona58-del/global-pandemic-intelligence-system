"use client";

import React, { useState } from "react";
import { Activity, ShieldCheck, Heart, AlertTriangle, ChevronRight, BarChart3, TrendingUp, Info } from "lucide-react";
import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer, LineChart, Line, Legend } from "recharts";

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
}

export default function ForecastPanel({
  countryName,
  countryCode,
  historicalData,
  lstmPredictions,
  prophetPredictions,
  latestVaxPct,
  latestStressIndex,
  projectedHerdImmunityDays
}: ForecastPanelProps) {
  const [activeTab, setActiveTab] = useState<"LOAD" | "FORECAST">("LOAD");

  // Format prediction dataset for comparative chart overlays
  const getComparativeChartData = () => {
    if (historicalData.length === 0) return [];
    
    const lastHistorical = historicalData[historicalData.length - 1];
    
    // Add baseline historical point
    const data = [
      {
        date: lastHistorical.date,
        historical: lastHistorical.cases,
        lstm: lastHistorical.cases,
        prophet: lastHistorical.cases,
        lstmLower: lastHistorical.cases,
        lstmUpper: lastHistorical.cases,
        prophetLower: lastHistorical.cases,
        prophetUpper: lastHistorical.cases,
      }
    ];

    // Combine LSTM forecasts
    lstmPredictions.forEach((pred) => {
      const prophetPred = prophetPredictions.find((p) => p.horizon === pred.horizon) || pred;
      
      data.push({
        date: pred.targetDate,
        historical: null as any,
        lstm: pred.predictedCases,
        prophet: prophetPred.predictedCases,
        lstmLower: pred.confidenceLower,
        lstmUpper: pred.confidenceUpper,
        prophetLower: prophetPred.confidenceLower,
        prophetUpper: prophetPred.confidenceUpper,
      });
    });

    return data;
  };

  const chartData = getComparativeChartData();
  const activePrediction = lstmPredictions[0] || { explanation: "Stable baseline containment." };

  return (
    <div className="absolute top-24 right-4 bottom-24 w-[22rem] z-40 flex flex-col gap-3 pointer-events-auto">
      
      {/* 1. Header Information HUD */}
      <div className="glass-panel p-4 rounded-lg flex flex-col gap-2 shadow-xl shrink-0">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-1.5">
            <TrendingUp className="w-4 h-4 text-cyber-400" />
            <h2 className="tech-mono text-[10px] tracking-widest font-bold text-zinc-300">
              AI_FORECAST_ENGINE
            </h2>
          </div>
          <span className="text-[8.5px] font-mono text-zinc-400 font-bold bg-zinc-900 border border-zinc-800 px-1.5 py-0.5 rounded uppercase">
            SECTOR: {countryCode}
          </span>
        </div>

        {/* Dynamic HUD tab switchers */}
        <div className="grid grid-cols-2 gap-1 text-[8.5px] font-mono font-bold tracking-wider pt-1 shrink-0">
          <button
            onClick={() => setActiveTab("LOAD")}
            className={`py-1 rounded text-center border transition-all ${
              activeTab === "LOAD"
                ? "bg-cyber-500/10 border-cyber-500/40 text-cyber-400"
                : "bg-zinc-950/40 border-zinc-800/80 text-zinc-500 hover:text-zinc-300"
            }`}
          >
            LOAD_TELEMETRY
          </button>
          <button
            onClick={() => setActiveTab("FORECAST")}
            className={`py-1 rounded text-center border transition-all ${
              activeTab === "FORECAST"
                ? "bg-cyber-500/10 border-cyber-500/40 text-cyber-400"
                : "bg-zinc-950/40 border-zinc-800/80 text-zinc-500 hover:text-zinc-300"
            }`}
          >
            NEURAL_PROJECTIONS
          </button>
        </div>
      </div>

      {/* 2. Analytical Charts Display HUD */}
      <div className="flex-1 glass-panel rounded-lg shadow-xl overflow-hidden flex flex-col p-4 gap-3.5 border-t border-zinc-800/80">
        
        {activeTab === "LOAD" ? (
          <div className="flex-1 flex flex-col gap-4 overflow-hidden">
            {/* Hospital stress progress gauges */}
            <div className="flex flex-col gap-1.5 font-mono text-[9px] shrink-0">
              <span className="text-zinc-500 uppercase tracking-widest text-[8px]">
                ACTIVE_IMMUNIZATION_SHIELD
              </span>
              <div className="flex justify-between items-center text-zinc-300 font-bold">
                <span>VACCINATION_RATE</span>
                <span className="text-cyber-400 glow-cyan">{latestVaxPct.toFixed(1)}%</span>
              </div>
              <div className="w-full h-1.5 bg-zinc-950 rounded border border-zinc-900 overflow-hidden">
                <div 
                  className="h-full bg-cyber-500 shadow-[0_0_6px_#06b6d4] transition-all duration-500" 
                  style={{ width: `${latestVaxPct}%` }}
                />
              </div>
              <div className="flex justify-between items-center text-[7.5px] text-zinc-500 uppercase font-bold pt-0.5">
                <span>HERD_THRESHOLD: 80%</span>
                <span className={latestVaxPct >= 80 ? "text-emergency-green" : "text-cyber-400 glow-cyan"}>
                  {latestVaxPct >= 80 ? "SHIELD SECURED" : (projectedHerdImmunityDays ? `${projectedHerdImmunityDays} DAYS TO COV` : "CALCULATING...")}
                </span>
              </div>
            </div>

            {/* Historical ICU loading rates chart */}
            <div className="flex-1 flex flex-col gap-2 overflow-hidden">
              <span className="text-[8.5px] font-mono font-bold text-zinc-500 uppercase tracking-widest">
                HISTORICAL_OUTBREAK_DELTA
              </span>
              <div className="flex-1 bg-zinc-950/40 rounded border border-zinc-900/60 p-2 overflow-hidden">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={historicalData} margin={{ top: 5, right: 5, left: -25, bottom: 0 }}>
                    <defs>
                      <linearGradient id="colorCases" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#f43f5e" stopOpacity={0.2}/>
                        <stop offset="95%" stopColor="#f43f5e" stopOpacity={0.01}/>
                      </linearGradient>
                    </defs>
                    <XAxis dataKey="date" tick={{ fill: "#52525b", fontSize: 7 }} stroke="#27272a" />
                    <YAxis tick={{ fill: "#52525b", fontSize: 7 }} stroke="#27272a" />
                    <Tooltip 
                      contentStyle={{ background: "#09090b", borderColor: "#27272a", fontSize: 9, fontFamily: "monospace" }}
                      itemStyle={{ color: "#d4d4d8" }}
                    />
                    <Area type="monotone" dataKey="cases" stroke="#f43f5e" strokeWidth={1.5} fillOpacity={1} fill="url(#colorCases)" name="Daily Cases" />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Total telemetry status reads */}
            <div className="grid grid-cols-2 gap-3 border-t border-zinc-900 pt-3.5 shrink-0 text-[9px] font-mono">
              <div className="flex flex-col gap-0.5">
                <span className="text-zinc-500 uppercase tracking-widest text-[7.5px]">EPIDEMIC_SPEED</span>
                <span className="text-zinc-200 font-bold">R0_FACTOR: {historicalData[historicalData.length-1]?.vaccinationPct > 80 ? "0.92" : "1.24"}</span>
                <span className="text-emergency-amber font-bold">SURGE ACTIVE</span>
              </div>
              <div className="flex flex-col gap-0.5">
                <span className="text-zinc-500 uppercase tracking-widest text-[7.5px]">HOSPITAL_LOADS</span>
                <span className="text-zinc-200 font-bold">STRESS: {latestStressIndex.toFixed(1)} / 100</span>
                <span className={latestStressIndex > 60 ? "text-emergency-red animate-pulse" : "text-cyber-400"}>
                  {latestStressIndex > 60 ? "CRITICAL LIMIT" : "MONITORED"}
                </span>
              </div>
            </div>
          </div>
        ) : (
          <div className="flex-1 flex flex-col gap-4 overflow-hidden">
            {/* Comparative forecasts charts */}
            <div className="flex-1 flex flex-col gap-2 overflow-hidden">
              <span className="text-[8.5px] font-mono font-bold text-zinc-500 uppercase tracking-widest">
                LSTM_NEURAL_VS_PROPHET_ENSEMBLE
              </span>
              
              <div className="flex-1 bg-zinc-950/40 rounded border border-zinc-900/60 p-2 overflow-hidden">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={chartData} margin={{ top: 5, right: 5, left: -25, bottom: 0 }}>
                    <XAxis dataKey="date" tick={{ fill: "#52525b", fontSize: 7 }} stroke="#27272a" />
                    <YAxis tick={{ fill: "#52525b", fontSize: 7 }} stroke="#27272a" />
                    <Tooltip 
                      contentStyle={{ background: "#09090b", borderColor: "#27272a", fontSize: 9, fontFamily: "monospace" }}
                    />
                    <Legend verticalAlign="top" height={20} wrapperStyle={{ fontSize: 7 }} />
                    <Line type="monotone" dataKey="historical" stroke="#f43f5e" strokeWidth={1.5} name="Historical" dot={false} />
                    <Line type="monotone" dataKey="lstm" stroke="#22d3ee" strokeWidth={1.5} strokeDasharray="3 3" name="LSTM Neural" />
                    <Line type="monotone" dataKey="prophet" stroke="#f59e0b" strokeWidth={1.5} strokeDasharray="3 3" name="Prophet Additive" />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* AI Trend Diagnosis Log */}
            <div className="flex flex-col gap-2 border-t border-zinc-900 pt-3.5 shrink-0 overflow-y-auto max-h-36 scrollbar-thin scrollbar-thumb-zinc-800">
              <span className="text-[8.5px] font-mono font-bold text-zinc-500 uppercase tracking-widest flex items-center gap-1">
                <Info className="w-3 h-3 text-cyber-400" />
                AI_EPIDEMIC_DIGNOSIS_LOG
              </span>
              <p className="text-[8.5px] font-mono text-zinc-400 leading-relaxed bg-zinc-950/80 border border-zinc-900 rounded p-2.5">
                {activePrediction.explanation}
              </p>
            </div>
          </div>
        )}

        {/* HUD footer readout */}
        <div className="h-4 shrink-0 flex items-center justify-between text-[7px] font-mono text-zinc-600 tracking-widest uppercase">
          <span>FORECAST_MODEL: ON</span>
          <span>CI_CONFIDENCE: 95%</span>
        </div>
      </div>
    </div>
  );
}
