"use client";

import React, { useState, useEffect } from "react";
import { Activity, ShieldAlert, Heart, Info, AlertTriangle, Shield, CheckCircle, Database, TrendingUp, Cpu, Award } from "lucide-react";
import { Card, Badge, StatusChip, ProgressBar, MetricCard, Table, Button } from "@/components/UI/DesignSystem";
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from "recharts";

// ==========================================
// 1. HEALTHCARE MONITORING WIDGET
// ==========================================
interface HealthcareMonitorWidgetProps {
  countryName: string;
  totalBeds: number;
  occupiedBeds: number;
  ventRate: number;
  ppeDays: number | null;
  staffInfected: number;
  stressIndex: number;
}

export const HealthcareMonitorWidget: React.FC<HealthcareMonitorWidgetProps> = ({
  countryName,
  totalBeds,
  occupiedBeds,
  ventRate,
  ppeDays,
  staffInfected,
  stressIndex,
}) => {
  const occupancy = totalBeds > 0 ? (occupiedBeds / totalBeds) * 100 : 0;
  
  let stressLevel = "STABLE";
  let stressColor: "primary" | "success" | "warning" | "danger" = "success";
  if (stressIndex > 70) {
    stressLevel = "CRITICAL CAPACITY";
    stressColor = "danger";
  } else if (stressIndex > 40) {
    stressLevel = "HIGH LOADING";
    stressColor = "warning";
  } else if (stressIndex > 20) {
    stressLevel = "ELEVATED";
    stressColor = "primary";
  }

  return (
    <Card className="flex flex-col gap-4 w-full">
      <div className="flex justify-between items-center border-b border-slate-100 pb-2">
        <span className="text-xs font-bold text-eoc-blue flex items-center gap-1.5 font-mono uppercase">
          <Heart className="w-3.5 h-3.5 text-eoc-red" /> Healthcare Telemetry: {countryName}
        </span>
        <Badge variant={stressColor === "danger" ? "danger" : (stressColor === "warning" ? "warning" : "info")}>
          {stressLevel}
        </Badge>
      </div>

      <div className="grid grid-cols-2 gap-4">
        <MetricCard label="ICU Beds" value={`${occupiedBeds}/${totalBeds}`} subtext={`${occupancy.toFixed(0)}% Occupied`} />
        <MetricCard label="Ventilator Load" value={`${(ventRate * 100).toFixed(0)}%`} subtext="Active Allocations" />
      </div>

      <div className="flex flex-col gap-1">
        <div className="flex justify-between items-center text-[10px] font-bold text-slate-500">
          <span>Healthcare Stress Index</span>
          <span>{stressIndex.toFixed(1)}/100</span>
        </div>
        <ProgressBar value={stressIndex} variant={stressColor} />
      </div>

      <div className="flex justify-between items-center text-[11px] font-medium text-slate-600 border-t border-slate-100 pt-2">
        <span className="flex items-center gap-1">
          <AlertTriangle className="w-3.5 h-3.5 text-eoc-amber" /> Infected Staff: {staffInfected}
        </span>
        <span className="flex items-center gap-1">
          <Info className="w-3.5 h-3.5 text-eoc-blue" /> PPE: {ppeDays ? `${ppeDays} Days` : "Critical"}
        </span>
      </div>
    </Card>
  );
};

// ==========================================
// 2. VACCINE INTELLIGENCE WIDGET
// ==========================================
interface VaccineIntelligenceWidgetProps {
  countryName: string;
  vaxPct: number;
  herdImmunityDays: number | null;
  variantEfficacies: { variant: string; efficacy: number; antibodyLevel: number }[];
}

export const VaccineIntelligenceWidget: React.FC<VaccineIntelligenceWidgetProps> = ({
  countryName,
  vaxPct,
  herdImmunityDays,
  variantEfficacies,
}) => {
  return (
    <Card className="flex flex-col gap-4 w-full">
      <div className="flex justify-between items-center border-b border-slate-100 pb-2">
        <span className="text-xs font-bold text-eoc-blue flex items-center gap-1.5 font-mono uppercase">
          <Shield className="w-3.5 h-3.5 text-eoc-green" /> Vaccine Coverage: {countryName}
        </span>
        <Badge variant={vaxPct >= 80 ? "success" : "warning"}>
          {vaxPct >= 80 ? "Herd Barrier Achieved" : "Building Immunity"}
        </Badge>
      </div>

      <div className="grid grid-cols-2 gap-4">
        <MetricCard label="Population Vaccinated" value={`${vaxPct.toFixed(1)}%`} />
        <MetricCard 
          label="Herd Immunity target" 
          value={herdImmunityDays ? `${herdImmunityDays} Days` : "Complete"} 
          subtext="Projected Timeline" 
        />
      </div>

      <div className="flex flex-col gap-2">
        <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider font-mono">
          Antibody Protection vs Active Lineages
        </span>
        <Table headers={["Variant", "Efficacy", "Antibody Decay"]}>
          {variantEfficacies.map((v, idx) => (
            <tr key={idx} className="hover:bg-slate-50">
              <td className="px-4 py-2 font-semibold text-slate-800">{v.variant}</td>
              <td className="px-4 py-2 text-eoc-green font-bold">{v.efficacy}%</td>
              <td className="px-4 py-2 text-slate-500">{v.antibodyLevel.toFixed(2)} Index</td>
            </tr>
          ))}
        </Table>
      </div>
    </Card>
  );
};

// ==========================================
// 3. MUTATION TRACKING WIDGET
// ==========================================
interface MutationTrackingWidgetProps {
  countryName: string;
  mutationsList: { lineage: string; cases: number; dateDetected: string; evasionRate: number }[];
}

export const MutationTrackingWidget: React.FC<MutationTrackingWidgetProps> = ({
  countryName,
  mutationsList,
}) => {
  return (
    <Card className="flex flex-col gap-3 w-full">
      <div className="flex justify-between items-center border-b border-slate-100 pb-2">
        <span className="text-xs font-bold text-eoc-blue flex items-center gap-1.5 font-mono uppercase">
          <Database className="w-3.5 h-3.5 text-eoc-amber" /> Genomic Mutation Logs: {countryName}
        </span>
        <Badge variant="info">Lineage Records</Badge>
      </div>

      <Table headers={["Variant Lineage", "Cases", "Evasion Rate", "Detected Date"]}>
        {mutationsList.map((m, idx) => (
          <tr key={idx} className="hover:bg-slate-50">
            <td className="px-4 py-2 font-bold text-slate-800">{m.lineage}</td>
            <td className="px-4 py-2 font-semibold text-slate-700">{m.cases.toLocaleString()}</td>
            <td className="px-4 py-2 text-eoc-red font-semibold">{(m.evasionRate * 100).toFixed(0)}%</td>
            <td className="px-4 py-2 font-mono text-[10px] text-slate-500">{m.dateDetected}</td>
          </tr>
        ))}
      </Table>
    </Card>
  );
};

// ==========================================
// 4. DISEASE VERIFICATION WIDGET
// ==========================================
interface DiseaseVerificationWidgetProps {
  claim: { disease: string; location: string; cases: number; deaths: number };
  status: "CONFIRMED" | "LIKELY_TRUE" | "UNVERIFIED" | "CONFLICTING" | "LIKELY_FALSE";
  confidenceScore: number;
  summary: string;
  evidenceSources: { provider: string; trustScore: number }[];
}

export const DiseaseVerificationWidget: React.FC<DiseaseVerificationWidgetProps> = ({
  claim,
  status,
  confidenceScore,
  summary,
  evidenceSources,
}) => {
  return (
    <Card className="flex flex-col gap-4 w-full">
      <div className="flex justify-between items-center border-b border-slate-100 pb-2">
        <span className="text-xs font-bold text-eoc-blue flex items-center gap-1.5 font-mono uppercase">
          <CheckCircle className="w-3.5 h-3.5 text-eoc-green" /> AI Outbreak Evidence Verification
        </span>
        <StatusChip status={status} />
      </div>

      <div className="bg-slate-50 rounded-lg p-3 border border-slate-200/50 flex flex-col gap-2">
        <span className="text-[9px] font-bold text-slate-400 uppercase tracking-wider font-mono">
          Extracted Claims
        </span>
        <div className="grid grid-cols-2 gap-3 text-xs text-slate-700">
          <div>
            <strong className="text-slate-500 font-semibold block">Disease</strong>
            {claim.disease}
          </div>
          <div>
            <strong className="text-slate-500 font-semibold block">Location</strong>
            {claim.location}
          </div>
          <div>
            <strong className="text-slate-500 font-semibold block">Cases</strong>
            {claim.cases.toLocaleString()}
          </div>
          <div>
            <strong className="text-slate-500 font-semibold block">Deaths</strong>
            {claim.deaths.toLocaleString()}
          </div>
        </div>
      </div>

      <div className="flex flex-col gap-1.5">
        <div className="flex justify-between items-center text-[10px] font-bold text-slate-500">
          <span>AI Evidence Alignment Index</span>
          <span>{confidenceScore.toFixed(0)}%</span>
        </div>
        <ProgressBar value={confidenceScore} variant={confidenceScore > 70 ? "success" : "warning"} />
      </div>

      <div className="flex flex-col gap-1">
        <span className="text-[9px] font-bold text-slate-400 uppercase tracking-wider font-mono">
          Verification Summary
        </span>
        <p className="text-xs text-slate-600 leading-normal font-medium">
          {summary}
        </p>
      </div>

      <div className="flex flex-col gap-1.5 border-t border-slate-100 pt-3">
        <span className="text-[9px] font-bold text-slate-400 uppercase tracking-wider font-mono">
          Reference Registry Providers
        </span>
        <div className="flex gap-2">
          {evidenceSources.map((s, idx) => (
            <div key={idx} className="bg-slate-50 border border-slate-200/60 rounded px-2.5 py-1 text-[9px] font-semibold text-slate-600 flex items-center gap-1 font-mono">
              <span>{s.provider}</span>
              <span className="text-eoc-green font-bold">({s.trustScore}%)</span>
            </div>
          ))}
        </div>
      </div>
    </Card>
  );
};

// ==========================================
// 5. AI FORECAST WIDGET
// ==========================================
interface AIForecastWidgetProps {
  countryName: string;
  data: { date: string; actual: number; lstm?: number; prophet?: number }[];
}

export const AIForecastWidget: React.FC<AIForecastWidgetProps> = ({
  countryName,
  data,
}) => {
  return (
    <Card className="flex flex-col gap-3 w-full">
      <div className="flex justify-between items-center border-b border-slate-100 pb-2">
        <span className="text-xs font-bold text-eoc-blue flex items-center gap-1.5 font-mono uppercase">
          <TrendingUp className="w-3.5 h-3.5 text-eoc-blue animate-pulse" /> Neural Forecast Engine: {countryName}
        </span>
        <Badge variant="info">LSTM & Prophet Ensembles</Badge>
      </div>

      <div className="w-full h-48 mt-1">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data}>
            <CartesianGrid strokeDasharray="3 3" stroke="#F1F5F9" />
            <XAxis dataKey="date" tick={{ fontSize: 9 }} stroke="#94A3B8" />
            <YAxis tick={{ fontSize: 9 }} stroke="#94A3B8" />
            <Tooltip contentStyle={{ fontSize: 10, background: "#FFFFFF", borderRadius: 4 }} />
            <Legend wrapperStyle={{ fontSize: 10 }} />
            <Line type="monotone" dataKey="actual" name="Actual Cases" stroke="#475569" strokeWidth={2} dot={false} />
            <Line type="monotone" dataKey="lstm" name="LSTM Projection" stroke="#0F4C81" strokeDasharray="5 5" strokeWidth={2} dot={false} />
            <Line type="monotone" dataKey="prophet" name="Prophet Trend" stroke="#ED6C02" strokeDasharray="3 3" strokeWidth={2} dot={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
};

// ==========================================
// 6. RISK MATRIX WIDGET
// ==========================================
interface RiskMatrixWidgetProps {
  countryName: string;
  exposure: number;
  readiness: number;
  vulnerability: number;
  compositeScore: number;
}

export const RiskMatrixWidget: React.FC<RiskMatrixWidgetProps> = ({
  countryName,
  exposure,
  readiness,
  vulnerability,
  compositeScore,
}) => {
  return (
    <Card className="flex flex-col gap-4 w-full">
      <div className="flex justify-between items-center border-b border-slate-100 pb-2">
        <span className="text-xs font-bold text-eoc-blue flex items-center gap-1.5 font-mono uppercase">
          <Activity className="w-3.5 h-3.5 text-[#0F4C81]" /> Exposure & Resilience Matrix: {countryName}
        </span>
        <Badge variant={compositeScore > 60 ? "danger" : (compositeScore > 30 ? "warning" : "success")}>
          Composite Score: {compositeScore.toFixed(0)}
        </Badge>
      </div>

      <div className="grid grid-cols-3 gap-3">
        <div className="bg-slate-50 border border-slate-200/50 rounded-lg p-3 text-center">
          <span className="text-[8px] font-bold text-slate-400 uppercase tracking-wider block">Transmission Exposure</span>
          <span className="text-lg font-extrabold text-eoc-red leading-none mt-1 block">{exposure}%</span>
        </div>
        <div className="bg-slate-50 border border-slate-200/50 rounded-lg p-3 text-center">
          <span className="text-[8px] font-bold text-slate-400 uppercase tracking-wider block">Clinical Readiness</span>
          <span className="text-lg font-extrabold text-eoc-green leading-none mt-1 block">{readiness}%</span>
        </div>
        <div className="bg-slate-50 border border-slate-200/50 rounded-lg p-3 text-center">
          <span className="text-[8px] font-bold text-slate-400 uppercase tracking-wider block">Community Vulnerability</span>
          <span className="text-lg font-extrabold text-eoc-amber leading-none mt-1 block">{vulnerability}%</span>
        </div>
      </div>
    </Card>
  );
};

// ==========================================
// 7. POLICY RECOMMENDATIONS WIDGET
// ==========================================
interface RecommendationsWidgetProps {
  countryName: string;
  recommendations: { category: string; description: string; priority: "HIGH" | "MEDIUM" | "LOW" }[];
}

export const RecommendationsWidget: React.FC<RecommendationsWidgetProps> = ({
  countryName,
  recommendations,
}) => {
  return (
    <Card className="flex flex-col gap-3 w-full">
      <div className="flex justify-between items-center border-b border-slate-100 pb-2">
        <span className="text-xs font-bold text-eoc-blue flex items-center gap-1.5 font-mono uppercase">
          <Award className="w-3.5 h-3.5 text-eoc-blue" /> EOC Clinical Directives & Recommendations
        </span>
        <Badge variant="info">Advisory Bulletin</Badge>
      </div>

      <div className="flex flex-col gap-3">
        {recommendations.map((r, idx) => (
          <div key={idx} className="bg-slate-50 border border-slate-200/60 rounded-md p-3 flex flex-col gap-1">
            <div className="flex justify-between items-center">
              <span className="text-[9px] font-bold text-[#0F4C81] uppercase tracking-wider font-mono">
                {r.category}
              </span>
              <Badge variant={r.priority === "HIGH" ? "danger" : (r.priority === "MEDIUM" ? "warning" : "neutral")}>
                {r.priority} Priority
              </Badge>
            </div>
            <p className="text-[11px] font-semibold text-slate-600 mt-1 leading-normal">
              {r.description}
            </p>
          </div>
        ))}
      </div>
    </Card>
  );
};
