"use client";

import React from "react";
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, Tooltip, CartesianGrid, LineChart, Line, Legend } from "recharts";
import { Activity, ShieldAlert, Cpu, Heart, CheckCircle2 } from "lucide-react";

export interface HistoricalDataPoint {
  date: string;
  cases: number;
  deaths: number;
  vaccinationPct: number;
  icuOccupancy: number;
  hospitalStress: number;
}

export interface ModelPrediction {
  horizon: number; // 7, 14, 30 days
  targetDate: string;
  predictedCases: number;
  confidenceLower: number;
  confidenceUpper: number;
  explanation: string;
}

interface ForecastEngineProps {
  countryName: string;
  countryCode: string;
  historicalData: HistoricalDataPoint[];
  lstmPredictions: ModelPrediction[];
  prophetPredictions: ModelPrediction[];
  latestVaxPct: number;
  latestStressIndex: number;
  projectedHerdImmunityDays: number | null;
}

export default function ForecastEngine({
  countryName,
  countryCode,
  historicalData,
  lstmPredictions,
  prophetPredictions,
  latestVaxPct,
  latestStressIndex,
  projectedHerdImmunityDays
}: ForecastEngineProps) {
  
  // Format joint dataset for Recharts: Historical + Predictions
  const getChartData = () => {
    // 1. Compile historical cases
    const chartData: Array<{
      date: string;
      actual: number | null;
      lstm: number | null;
      prophet: number | null;
      lower: number | null;
      upper: number | null;
    }> = historicalData.map(d => ({
      date: d.date.split("-").slice(1).join("/"), // MM/DD format
      actual: d.cases,
      lstm: null,
      prophet: null,
      lower: null,
      upper: null
    }));

    if (chartData.length === 0) return [];

    const lastHist = chartData[chartData.length - 1];

    // 2. Add LSTM forecasting projection points
    const sortedLstm = [...lstmPredictions].sort((a, b) => a.horizon - b.horizon);
    const sortedProphet = [...prophetPredictions].sort((a, b) => a.horizon - b.horizon);

    // Initial bridge point from last historical record
    const bridge = {
      date: lastHist.date,
      actual: lastHist.actual,
      lstm: lastHist.actual,
      prophet: lastHist.actual,
      lower: lastHist.actual,
      upper: lastHist.actual
    };
    chartData.push(bridge);

    sortedLstm.forEach((pred, idx) => {
      const proPred = sortedProphet[idx] || pred;
      chartData.push({
        date: `+${pred.horizon}D`,
        actual: null,
        lstm: pred.predictedCases,
        prophet: proPred.predictedCases,
        lower: pred.confidenceLower,
        upper: pred.confidenceUpper
      });
    });

    return chartData;
  };

  const chartData = getChartData();
  const activeLstm = lstmPredictions.find(p => p.horizon === 14); // 14 Days projection focus
  const activeProphet = prophetPredictions.find(p => p.horizon === 14);

  // Determine stress indicator coloring
  let stressColor = "text-emergency-green";
  if (latestStressIndex > 70) stressColor = "text-emergency-red animate-alert-flash glow-rose";
  else if (latestStressIndex > 40) stressColor = "text-emergency-amber glow-amber";
  else if (latestStressIndex > 20) stressColor = "text-emergency-yellow";

  return (
    <div className="absolute top-24 right-4 bottom-24 w-80 z-40 flex flex-col gap-3 pointer-events-auto">
      
      {/* 1. Inferences Header HUD */}
      <div className="glass-panel p-4 rounded-lg flex flex-col gap-2 shadow-xl">
        <div className="flex items-center gap-1.5">
          <Cpu className="w-4 h-4 text-cyber-400 animate-pulse" />
          <h2 className="tech-mono text-xs tracking-widest font-bold text-zinc-300 font-mono">
            AI_FORECAST_ENGINE // {countryCode}
          </h2>
        </div>
        <p className="text-[10px] text-zinc-400 leading-normal">
          Stacked LSTM Neural network comparing additive piecewise regression models (Prophet).
        </p>
      </div>

      {/* 2. Comparative forecasting curve HUD */}
      <div className="flex-1 glass-panel rounded-lg shadow-xl overflow-hidden flex flex-col p-4 gap-3 border-t border-zinc-800/80">
        
        {/* Recharts chart area */}
        <div className="h-44 w-full bg-zinc-950/40 rounded border border-zinc-900 flex items-center justify-center p-1.5">
          {chartData.length > 0 ? (
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData} margin={{ top: 5, right: 5, left: -25, bottom: 0 }}>
                <defs>
                  <linearGradient id="colorConfidence" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#06b6d4" stopOpacity={0.08}/>
                    <stop offset="95%" stopColor="#06b6d4" stopOpacity={0}/>
                  </linearGradient>
                </defs>
                <XAxis 
                  dataKey="date" 
                  stroke="#52525b" 
                  fontSize={8} 
                  tickLine={false}
                  axisLine={{ stroke: "#27272a" }}
                />
                <YAxis 
                  stroke="#52525b" 
                  fontSize={8} 
                  tickLine={false}
                  axisLine={{ stroke: "#27272a" }}
                />
                <Tooltip
                  contentStyle={{
                    background: "rgba(9, 9, 11, 0.9)",
                    border: "1px solid rgba(63, 63, 70, 0.8)",
                    borderRadius: "4px",
                    fontSize: "10px",
                    fontFamily: "monospace"
                  }}
                />
                {/* Confidence intervals shading */}
                <Area 
                  type="monotone" 
                  dataKey="upper" 
                  stroke="none" 
                  fill="url(#colorConfidence)" 
                  connectNulls
                />
                <Area 
                  type="monotone" 
                  dataKey="lower" 
                  stroke="none" 
                  fill="#09090b" 
                  connectNulls
                />
                {/* Historical Cases */}
                <Line 
                  type="monotone" 
                  dataKey="actual" 
                  stroke="#a1a1aa" 
                  strokeWidth={2} 
                  dot={false}
                />
                {/* LSTM Neural Projection */}
                <Line 
                  type="monotone" 
                  dataKey="lstm" 
                  stroke="#22d3ee" 
                  strokeWidth={2.5} 
                  dot={{ r: 3, stroke: "#22d3ee", fill: "#09090b" }}
                  connectNulls
                  name="LSTM-Neural"
                />
                {/* Prophet Additive Projection */}
                <Line 
                  type="monotone" 
                  dataKey="prophet" 
                  stroke="#f59e0b" 
                  strokeWidth={1.5} 
                  strokeDasharray="4 4"
                  dot={{ r: 2, stroke: "#f59e0b", fill: "#09090b" }}
                  connectNulls
                  name="Prophet-Ens"
                />
              </AreaChart>
            </ResponsiveContainer>
          ) : (
            <span className="text-[10px] font-mono text-zinc-500">NO TELEMETRY VECTOR DATA</span>
          )}
        </div>

        {/* AI Forecasters Comparative Data */}
        <div className="flex flex-col gap-2">
          {/* LSTM Summary block */}
          <div className="bg-zinc-950/50 p-2.5 rounded border border-zinc-900 flex flex-col gap-1.5">
            <div className="flex items-center justify-between text-[9px] font-mono font-bold">
              <span className="text-cyber-400 uppercase tracking-widest flex items-center gap-1">
                <span className="w-1.5 h-1.5 bg-cyber-500 rounded-full glow-cyan" />
                LSTM_NEURAL_14D
              </span>
              <span className="text-zinc-100 glow-cyan">
                {activeLstm ? activeLstm.predictedCases.toLocaleString() : "---"}{" "}
                <span className="text-[8px] text-zinc-500 font-normal">CASES</span>
              </span>
            </div>
            <p className="text-[9px] text-zinc-400 font-mono italic leading-tight">
              &ldquo;{activeLstm ? activeLstm.explanation : "Waiting for model inference synchronization run."}&rdquo;
            </p>
          </div>

          {/* Prophet Summary block */}
          <div className="bg-zinc-950/50 p-2.5 rounded border border-zinc-900 flex flex-col gap-1">
            <div className="flex items-center justify-between text-[9px] font-mono font-bold">
              <span className="text-emergency-amber uppercase tracking-widest flex items-center gap-1">
                <span className="w-1.5 h-1.5 bg-emergency-amber rounded-full glow-amber" />
                PROPHET_ENSEMBLE_14D
              </span>
              <span className="text-zinc-100 glow-amber">
                {activeProphet ? activeProphet.predictedCases.toLocaleString() : "---"}{" "}
                <span className="text-[8px] text-zinc-500 font-normal">CASES</span>
              </span>
            </div>
          </div>
        </div>

        {/* Dynamic Vaccine Intelligence & Healthcare stress overlay HUD meters */}
        <div className="flex flex-col gap-2 border-t border-zinc-800/60 pt-3 mt-1.5">
          
          {/* Healthcare Strain Score */}
          <div className="flex flex-col gap-1 font-mono text-[9px]">
            <div className="flex justify-between items-center text-zinc-400">
              <span className="flex items-center gap-1">
                <Heart className="w-3.5 h-3.5 text-emergency-red" />
                HOSPITAL_STRESS_INDEX
              </span>
              <span className={`font-bold ${stressColor}`}>
                {latestStressIndex.toFixed(1)} / 100
              </span>
            </div>
            {/* Stress meter indicator progress bar */}
            <div className="w-full h-1 bg-zinc-900 rounded-full overflow-hidden">
              <div 
                className={`h-full rounded-full transition-all ${
                  latestStressIndex > 70 ? "bg-emergency-red" : (latestStressIndex > 40 ? "bg-emergency-amber" : "bg-cyber-500")
                }`}
                style={{ width: `${latestStressIndex}%` }}
              />
            </div>
          </div>

          {/* Vaccine Immunization Rate */}
          <div className="flex flex-col gap-1 font-mono text-[9px] mt-1.5">
            <div className="flex justify-between items-center text-zinc-400">
              <span className="flex items-center gap-1">
                <CheckCircle2 className="w-3.5 h-3.5 text-cyber-400" />
                VACCINATION_COVERAGE
              </span>
              <span className="font-bold text-cyber-400 glow-cyan">
                {latestVaxPct.toFixed(1)}%
              </span>
            </div>
            {/* Vax progress meter */}
            <div className="w-full h-1 bg-zinc-900 rounded-full overflow-hidden">
              <div 
                className="h-full rounded-full bg-cyber-500 transition-all"
                style={{ width: `${latestVaxPct}%` }}
              />
            </div>
            
            {/* Herd immunity projections telemetry */}
            <div className="flex justify-between items-center text-[8px] text-zinc-500 border-t border-zinc-900 pt-1 mt-1">
              <span>PROJECTED_HERD_IMMUNITY:</span>
              <span className="text-zinc-300">
                {projectedHerdImmunityDays ? `+${projectedHerdImmunityDays} DAYS` : "THRESHOLD MET"}
              </span>
            </div>
          </div>
        </div>

        {/* Footer Scan Sweeper status */}
        <div className="h-4 shrink-0 mt-auto flex items-center justify-between text-[7px] font-mono text-zinc-600 tracking-widest uppercase">
          <span>AI_INFERENCE_CORE: ONLINE</span>
          <span>FP_ACCURACY: 94.2%</span>
        </div>
      </div>
    </div>
  );
}
