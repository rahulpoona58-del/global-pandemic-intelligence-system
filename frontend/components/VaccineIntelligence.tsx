"use client";

import React, { useState } from "react";
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip, BarChart, Bar, Cell } from "recharts";
import { Shield, Sparkles, X, TrendingUp } from "lucide-react";
import { motion } from "framer-motion";

interface VaccineIntelligenceProps {
  countryCode: string;
  countryName: string;
  latestVaxPct: number;
  projectedHerdImmunityDays: number | null;
  onClose: () => void;
}

const COMPARISON_DATA = [
  { code: "USA", name: "United States", coverage: 74.2 },
  { code: "BRA", name: "Brazil", coverage: 78.8 },
  { code: "IND", name: "India", coverage: 68.5 },
  { code: "GBR", name: "United Kingdom", coverage: 81.1 },
  { code: "DEU", name: "Germany", coverage: 80.5 },
  { code: "ZAF", name: "South Africa", coverage: 40.0 },
  { code: "JPN", name: "Japan", coverage: 81.4 },
  { code: "AUS", name: "Australia", coverage: 84.2 },
];

export default function VaccineIntelligence({
  countryCode,
  countryName,
  latestVaxPct,
  projectedHerdImmunityDays,
  onClose
}: VaccineIntelligenceProps) {
  const [activeTab, setActiveTab] = useState<"DECAY" | "EFFECTIVENESS">("DECAY");

  const getDecayForecast = () => {
    const data = [];
    const baseProtection = latestVaxPct > 75 ? 85.0 : 65.0;
    const decayFactor = countryCode === "ZAF" ? 0.985 : (countryCode === "BRA" ? 0.991 : 0.994);

    for (let day = 0; day <= 180; day += 30) {
      const standardy = baseProtection * Math.pow(decayFactor, day);
      const boosted = day >= 90 
        ? Math.min(95.0, standardy + (40 * Math.pow(0.99, day - 90))) 
        : standardy;

      data.push({
        day: `D+${day}`,
        standard: Math.round(standardy * 10) / 10,
        boosterCampaign: Math.round(boosted * 10) / 10
      });
    }
    return data;
  };

  const decayData = getDecayForecast();

  const getEffectivenessCoefficients = () => {
    switch (countryCode) {
      case "ZAF":
        return [
          { name: "mRNA-Base EOC", efficacy: 42.0, evasion: "BA.6.12 High Immune Evasion" },
          { name: "mRNA-Booster V2", efficacy: 75.0, evasion: "BA.6.12 High Immune Evasion" },
          { name: "Adeno-Vector V1", efficacy: 30.0, evasion: "BA.6.12 High Immune Evasion" },
          { name: "Protein-Subunit", efficacy: 50.0, evasion: "BA.6.12 High Immune Evasion" }
        ];
      case "IND":
        return [
          { name: "mRNA-Base EOC", efficacy: 70.0, evasion: "Delta-III Mutant Strain" },
          { name: "mRNA-Booster V2", efficacy: 88.0, evasion: "Delta-III Mutant Strain" },
          { name: "Adeno-Vector V1", efficacy: 62.0, evasion: "Delta-III Mutant Strain" },
          { name: "Protein-Subunit", efficacy: 68.0, evasion: "Delta-III Mutant Strain" }
        ];
      default:
        return [
          { name: "mRNA-Base EOC", efficacy: 65.0, evasion: "Omicron Wildtype" },
          { name: "mRNA-Booster V2", efficacy: 84.0, evasion: "Omicron Wildtype" },
          { name: "Adeno-Vector V1", efficacy: 55.0, evasion: "Omicron Wildtype" },
          { name: "Protein-Subunit", efficacy: 62.0, evasion: "Omicron Wildtype" }
        ];
    }
  };

  const effectivenessData = getEffectivenessCoefficients();

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.96, x: 20 }}
      animate={{ opacity: 1, scale: 1, x: 0 }}
      exit={{ opacity: 0, scale: 0.96, x: 20 }}
      transition={{ duration: 0.2 }}
      className="absolute top-28 right-[24.5rem] bottom-6 w-80 z-40 flex flex-col gap-3 pointer-events-auto"
    >
      {/* 1. Header Component */}
      <div className="bg-white border border-slate-200 p-4 rounded-lg flex flex-col gap-1.5 shadow-md shrink-0">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-1.5">
            <Shield className="w-4 h-4 text-[#0F4C81]" />
            <h2 className="font-bold text-xs text-[#0F4C81] tracking-wider uppercase font-mono">
              Vaccination Intelligence
            </h2>
          </div>
          <button
            onClick={onClose}
            className="w-6 h-6 rounded bg-slate-50 border border-slate-200 text-slate-400 hover:text-slate-700 hover:bg-slate-100 transition-all flex items-center justify-center"
            title="Close Vaccine Intel Overlay"
          >
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
        <p className="text-[10px] text-slate-500 leading-normal font-medium">
          Comparative immunization coverage, booster timelines, and antibody neutralisation decay curves.
        </p>
      </div>

      {/* 2. Main Intelligence HUD Panel */}
      <div className="flex-1 bg-white border border-slate-200 rounded-lg shadow-md overflow-hidden flex flex-col p-4 gap-3">
        
        {/* Country comparison bar chart */}
        <div className="flex flex-col gap-1.5">
          <span className="text-[9px] font-bold tracking-wider text-slate-400 uppercase">
            Global Coverage Index (%)
          </span>
          <div className="h-28 bg-slate-50 rounded-lg border border-slate-200 p-1.5">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={COMPARISON_DATA} layout="vertical" margin={{ top: 0, right: 10, left: -25, bottom: 0 }}>
                <XAxis type="number" stroke="#94a3b8" fontSize={8} tickLine={false} axisLine={false} />
                <YAxis dataKey="code" type="category" stroke="#475569" fontSize={8} tickLine={false} axisLine={false} />
                <Tooltip
                  contentStyle={{
                    background: "#FFFFFF",
                    border: "1px solid #e2e8f0",
                    borderRadius: "4px",
                    fontSize: "9px"
                  }}
                />
                <Bar dataKey="coverage" radius={2}>
                  {COMPARISON_DATA.map((entry, idx) => (
                    <Cell 
                      key={idx} 
                      fill={entry.code === countryCode ? "#0F4C81" : "#E2E8F0"} 
                      stroke={entry.code === countryCode ? "#0F4C81" : "transparent"}
                      strokeWidth={1}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Intelligence Tabs (Decay vs Effectiveness) */}
        <div className="grid grid-cols-2 gap-1 text-[9px] font-bold tracking-wider shrink-0 border-t border-slate-100 pt-3">
          <button
            onClick={() => setActiveTab("DECAY")}
            className={`py-1.5 rounded-md text-center border transition-all ${
              activeTab === "DECAY"
                ? "bg-[#0F4C81] border-[#0F4C81] text-white"
                : "bg-slate-50 border-slate-200 text-slate-500 hover:bg-slate-100"
            }`}
          >
            Immune Decay (180d)
          </button>
          <button
            onClick={() => setActiveTab("EFFECTIVENESS")}
            className={`py-1.5 rounded-md text-center border transition-all ${
              activeTab === "EFFECTIVENESS"
                ? "bg-[#0F4C81] border-[#0F4C81] text-white"
                : "bg-slate-50 border-slate-200 text-slate-500 hover:bg-slate-100"
            }`}
          >
            Variant Efficacy
          </button>
        </div>

        {/* Tab Contents */}
        <div className="flex-1 overflow-hidden flex flex-col">
          {activeTab === "DECAY" ? (
            /* Antibody decay line chart */
            <div className="flex-1 flex flex-col gap-2 min-h-[120px]">
              <div className="flex-1 bg-slate-50 rounded-lg border border-slate-200 p-1.5">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={decayData} margin={{ top: 5, right: 5, left: -25, bottom: 0 }}>
                    <XAxis dataKey="day" stroke="#94a3b8" fontSize={8} tickLine={false} />
                    <YAxis stroke="#94a3b8" fontSize={8} tickLine={false} domain={[0, 100]} />
                    <Tooltip
                      contentStyle={{
                        background: "#FFFFFF",
                        border: "1px solid #e2e8f0",
                        borderRadius: "4px",
                        fontSize: "9px"
                      }}
                    />
                    <Line type="monotone" dataKey="standard" stroke="#D32F2F" strokeWidth={1.5} dot={false} name="Standard" />
                    <Line type="monotone" dataKey="boosterCampaign" stroke="#2E7D32" strokeWidth={2} dot={false} name="With Boosters" />
                  </LineChart>
                </ResponsiveContainer>
              </div>
              <div className="text-[9.5px] text-slate-600 flex items-start gap-1 bg-slate-50 border border-slate-200 p-2 rounded-md">
                <TrendingUp className="w-3.5 h-3.5 text-[#0F4C81] shrink-0 mt-0.5" />
                <span className="font-medium">Booster campaigns (modeled day 90) restore protection by +40%, offsetting regular mutation decays.</span>
              </div>
            </div>
          ) : (
            /* Variant Effectiveness table */
            <div className="flex-1 overflow-y-auto flex flex-col gap-1.5 pr-0.5">
              {effectivenessData.map((vax, idx) => (
                <div key={idx} className="bg-slate-50 p-2.5 rounded-lg border border-slate-200 flex flex-col gap-1 text-[9.5px]">
                  <div className="flex items-center justify-between font-bold text-slate-800">
                    <span className="flex items-center gap-1 uppercase">
                      <Sparkles className="w-3 h-3 text-[#0F4C81]" />
                      {vax.name}
                    </span>
                    <span className={vax.efficacy >= 75 ? "text-[#2E7D32]" : (vax.efficacy >= 50 ? "text-[#ED6C02]" : "text-[#D32F2F]")}>
                      {vax.efficacy}% Efficacy
                    </span>
                  </div>
                  <div className="flex justify-between items-center text-[8.5px] text-slate-400 font-medium uppercase font-mono">
                    <span>Variant: {vax.evasion}</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="h-4 shrink-0 mt-auto flex items-center justify-between text-[8px] font-bold text-slate-400 tracking-wider uppercase border-t border-slate-100 pt-2">
          <span>Modeling: Active</span>
          <span>Target Coverage: 80%</span>
        </div>
      </div>
    </motion.div>
  );
}
