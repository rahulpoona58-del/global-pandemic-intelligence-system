"use client";

import React, { useState } from "react";
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid, BarChart, Bar, Cell } from "recharts";
import { Shield, Sparkles, AlertCircle, RefreshCw, X, TrendingUp } from "lucide-react";
import { motion } from "framer-motion";

interface VaccineIntelligenceProps {
  countryCode: string;
  countryName: string;
  latestVaxPct: number;
  projectedHerdImmunityDays: number | null;
  onClose: () => void;
}

// Country comparison datasets matching our seeded database
const COMPARISON_DATA = [
  { code: "USA", name: "United States", coverage: 74.2, color: "#22d3ee" },
  { code: "BRA", name: "Brazil", coverage: 78.8, color: "#f43f5e" },
  { code: "IND", name: "India", coverage: 68.5, color: "#eab308" },
  { code: "GBR", name: "United Kingdom", coverage: 81.1, color: "#10b981" },
  { code: "DEU", name: "Germany", coverage: 80.5, color: "#10b981" },
  { code: "ZAF", name: "South Africa", coverage: 40.0, color: "#f59e0b" },
  { code: "JPN", name: "Japan", coverage: 81.4, color: "#10b981" },
  { code: "AUS", name: "Australia", coverage: 84.2, color: "#10b981" },
];

export default function VaccineIntelligence({
  countryCode,
  countryName,
  latestVaxPct,
  projectedHerdImmunityDays,
  onClose
}: VaccineIntelligenceProps) {
  const [activeTab, setActiveTab] = useState<"DECAY" | "EFFECTIVENESS">("DECAY");

  // 1. Generate antibody protection decay forecast (Next 180 Days)
  // Decay curves correlate to active country booster speeds
  const getDecayForecast = () => {
    const data = [];
    const baseProtection = latestVaxPct > 75 ? 85.0 : 65.0;
    
    // South Africa (ZAF) decays faster due to low booster rates, USA/GBR decays slower
    const decayFactor = countryCode === "ZAF" ? 0.985 : (countryCode === "BRA" ? 0.991 : 0.994);

    for (let day = 0; day <= 180; day += 30) {
      const standardy = baseProtection * Math.pow(decayFactor, day);
      // Simulated boost from booster campaigns at day 90
      const boosted = day >= 90 
        ? Math.min(95.0, standardy + (40 * Math.pow(0.99, day - 90))) 
        : standardy;

      data.push({
        day: `D+${day}`,
        standard: round(standardy, 1),
        boosterCampaign: round(boosted, 1)
      });
    }
    return data;
  };

  const decayData = getDecayForecast();

  // 2. Vaccine effectiveness coefficients against active country variants
  // (USA -> BA.5/BA.6, India -> Delta-Cyber, ZAF -> Omicron-Tactical)
  const getEffectivenessCoefficients = () => {
    switch (countryCode) {
      case "ZAF":
        return [
          { name: "mRNA-Base", efficacy: 42.0, evasion: "BA.6.12 HIGH EVASION" },
          { name: "mRNA-Booster", efficacy: 75.0, evasion: "BA.6.12 HIGH EVASION" },
          { name: "Adeno-Vector", efficacy: 30.0, evasion: "BA.6.12 HIGH EVASION" },
          { name: "Protein-Subunit", efficacy: 50.0, evasion: "BA.6.12 HIGH EVASION" }
        ];
      case "IND":
        return [
          { name: "mRNA-Base", efficacy: 70.0, evasion: "DELTA-CYBER ELEVATED" },
          { name: "mRNA-Booster", efficacy: 88.0, evasion: "DELTA-CYBER ELEVATED" },
          { name: "Adeno-Vector", efficacy: 62.0, evasion: "DELTA-CYBER ELEVATED" },
          { name: "Protein-Subunit", efficacy: 68.0, evasion: "DELTA-CYBER ELEVATED" }
        ];
      default:
        return [
          { name: "mRNA-Base", efficacy: 65.0, evasion: "OMIKRON COMPATIBLE" },
          { name: "mRNA-Booster", efficacy: 84.0, evasion: "OMIKRON COMPATIBLE" },
          { name: "Adeno-Vector", efficacy: 55.0, evasion: "OMIKRON COMPATIBLE" },
          { name: "Protein-Subunit", efficacy: 62.0, evasion: "OMIKRON COMPATIBLE" }
        ];
    }
  };

  const effectivenessData = getEffectivenessCoefficients();

  const round = (num: number, dec: number) => {
    const factor = Math.pow(10, dec);
    return Math.round(num * factor) / factor;
  };

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.95, x: 20 }}
      animate={{ opacity: 1, scale: 1, x: 0 }}
      exit={{ opacity: 0, scale: 0.95, x: 20 }}
      transition={{ duration: 0.3 }}
      className="absolute top-24 right-[21.5rem] bottom-24 w-80 z-40 flex flex-col gap-3 pointer-events-auto"
    >
      {/* 1. Header with Close Trigger */}
      <div className="glass-panel p-4 rounded-lg flex flex-col gap-2 shadow-xl">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-1.5">
            <Shield className="w-4 h-4 text-cyber-400 animate-pulse" />
            <h2 className="tech-mono text-xs tracking-widest font-bold text-zinc-300">
              VACCINE_INTELLIGENCE
            </h2>
          </div>
          <button
            onClick={onClose}
            className="w-5 h-5 rounded flex items-center justify-center bg-zinc-900 border border-zinc-800 text-zinc-500 hover:text-zinc-300 hover:bg-zinc-800 transition-all"
            title="Close Vaccine Intel"
          >
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
        <p className="text-[10px] text-zinc-400 leading-normal">
          Comparative immunization tracking, booster projections, and antibody neutralisation decay timelines.
        </p>
      </div>

      {/* 2. Main Intelligence HUD Panel */}
      <div className="flex-1 glass-panel rounded-lg shadow-xl overflow-hidden flex flex-col p-4 gap-3 border-t border-zinc-800/80">
        
        {/* Country comparison bar chart */}
        <div className="flex flex-col gap-1.5">
          <span className="text-[9px] font-bold font-mono tracking-widest text-zinc-400 uppercase">
            GLOBAL_COMPARISON_INDEX (VACCINATIONS %)
          </span>
          <div className="h-28 bg-zinc-950/40 rounded border border-zinc-900 p-1.5">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={COMPARISON_DATA} layout="vertical" margin={{ top: 0, right: 10, left: -25, bottom: 0 }}>
                <XAxis type="number" stroke="#52525b" fontSize={7} tickLine={false} axisLine={false} />
                <YAxis dataKey="code" type="category" stroke="#a1a1aa" fontSize={8} tickLine={false} axisLine={false} />
                <Tooltip
                  contentStyle={{
                    background: "rgba(9, 9, 11, 0.9)",
                    border: "1px solid rgba(63, 63, 70, 0.8)",
                    borderRadius: "4px",
                    fontSize: "9px"
                  }}
                />
                <Bar dataKey="coverage" radius={2}>
                  {COMPARISON_DATA.map((entry, idx) => (
                    <Cell 
                      key={idx} 
                      fill={entry.code === countryCode ? "#22d3ee" : "#27272a"} 
                      stroke={entry.code === countryCode ? "#22d3ee" : "transparent"}
                      strokeWidth={1}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Intelligence Tabs (Decay vs Effectiveness) */}
        <div className="grid grid-cols-2 gap-1 text-[9px] font-mono font-bold tracking-wider shrink-0 border-t border-zinc-900 pt-3">
          <button
            onClick={() => setActiveTab("DECAY")}
            className={`py-1.5 rounded text-center border transition-all ${
              activeTab === "DECAY"
                ? "bg-cyber-500/10 border-cyber-500/40 text-cyber-400 font-bold"
                : "bg-zinc-950/40 border-zinc-800/80 text-zinc-500 hover:text-zinc-300 hover:border-zinc-700"
            }`}
          >
            IMMUNITY_DECAY_180D
          </button>
          <button
            onClick={() => setActiveTab("EFFECTIVENESS")}
            className={`py-1.5 rounded text-center border transition-all ${
              activeTab === "EFFECTIVENESS"
                ? "bg-cyber-500/10 border-cyber-500/40 text-cyber-400 font-bold"
                : "bg-zinc-950/40 border-zinc-800/80 text-zinc-500 hover:text-zinc-300 hover:border-zinc-700"
            }`}
          >
            VARIANT_EFFICACY
          </button>
        </div>

        {/* Tab Contents */}
        <div className="flex-1 overflow-hidden flex flex-col">
          {activeTab === "DECAY" ? (
            /* Antibody decay line chart */
            <div className="flex-1 flex flex-col gap-2 min-h-[120px]">
              <div className="flex-1 bg-zinc-950/40 rounded border border-zinc-900 p-1.5">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={decayData} margin={{ top: 5, right: 5, left: -25, bottom: 0 }}>
                    <XAxis dataKey="day" stroke="#52525b" fontSize={7} tickLine={false} />
                    <YAxis stroke="#52525b" fontSize={7} tickLine={false} domain={[0, 100]} />
                    <Tooltip
                      contentStyle={{
                        background: "rgba(9, 9, 11, 0.9)",
                        border: "1px solid rgba(63, 63, 70, 0.8)",
                        borderRadius: "4px",
                        fontSize: "9px"
                      }}
                    />
                    <Line type="monotone" dataKey="standard" stroke="#f43f5e" strokeWidth={1.5} dot={false} name="Standard Decay" />
                    <Line type="monotone" dataKey="boosterCampaign" stroke="#22d3ee" strokeWidth={2} dot={false} name="Booster Boost" />
                  </LineChart>
                </ResponsiveContainer>
              </div>
              <div className="text-[9px] text-zinc-400 font-mono flex items-start gap-1 bg-cyber-950/10 border border-cyber-500/10 p-2 rounded">
                <TrendingUp className="w-3.5 h-3.5 text-cyber-400 shrink-0 mt-0.5" />
                <span>Booster campaigns (scheduled day 90) boost antibody protection levels by +40%, avoiding immune decay drops.</span>
              </div>
            </div>
          ) : (
            /* Variant Effectiveness table */
            <div className="flex-1 overflow-y-auto flex flex-col gap-1.5 pr-0.5">
              {effectivenessData.map((vax, idx) => (
                <div key={idx} className="bg-zinc-950/50 p-2 rounded border border-zinc-900 flex flex-col gap-1 font-mono text-[9px]">
                  <div className="flex items-center justify-between font-bold text-zinc-300">
                    <span className="flex items-center gap-1 uppercase">
                      <Sparkles className="w-3 h-3 text-cyber-400" />
                      {vax.name}
                    </span>
                    <span className={vax.efficacy >= 75 ? "text-emergency-green glow-emerald" : (vax.efficacy >= 50 ? "text-emergency-yellow" : "text-emergency-red glow-rose")}>
                      {vax.efficacy}% EFFICACY
                    </span>
                  </div>
                  <div className="flex justify-between items-center text-[8px] text-zinc-500">
                    <span>PATHOGEN_STRAIN: {vax.evasion}</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="h-4 shrink-0 mt-auto flex items-center justify-between text-[7px] font-mono text-zinc-600 tracking-widest uppercase border-t border-zinc-900 pt-1.5">
          <span>ANTIBODY_MODELING: ACTIVE</span>
          <span>HERD_IMM_TARGET: 80%</span>
        </div>
      </div>
    </motion.div>
  );
}
