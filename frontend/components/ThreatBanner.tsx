"use client";

import React, { useState, useEffect } from "react";
import { ShieldAlert, Activity, Radio, Globe, Calendar, Clock, Shield, Cpu, CheckCircle } from "lucide-react";

interface ThreatBannerProps {
  selectedCountryName: string;
  selectedCountryCode: string;
  globalThreatIndex: number;
  activeHotspotsCount: number;
  criticalAlerts: string[];
  showVaxIntel: boolean;
  onVaxIntelToggle: () => void;
  showHcIntel: boolean;
  onHcIntelToggle: () => void;
  showAdvisor: boolean;
  onAdvisorToggle: () => void;
  countriesCount?: number;
  verifiedOutbreaksCount?: number;
  aiConfidencePct?: number;
}

export default function ThreatBanner({
  selectedCountryName,
  selectedCountryCode,
  globalThreatIndex,
  activeHotspotsCount,
  criticalAlerts,
  showVaxIntel,
  onVaxIntelToggle,
  showHcIntel,
  onHcIntelToggle,
  showAdvisor,
  onAdvisorToggle,
  countriesCount = 194, // Standard WHO member count
  verifiedOutbreaksCount = 8,
  aiConfidencePct = 94.6
}: ThreatBannerProps) {
  const [utcTime, setUtcTime] = useState<string>("");
  const [sysDate, setSysDate] = useState<string>("");

  useEffect(() => {
    const updateTime = () => {
      const now = new Date();
      const hours = String(now.getUTCHours()).padStart(2, "0");
      const minutes = String(now.getUTCMinutes()).padStart(2, "0");
      const seconds = String(now.getUTCSeconds()).padStart(2, "0");
      setUtcTime(`${hours}:${minutes}:${seconds} UTC`);

      const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
      const day = String(now.getUTCDate()).padStart(2, "0");
      const month = months[now.getUTCMonth()];
      const year = now.getUTCFullYear();
      setSysDate(`${day} ${month} ${year}`);
    };

    updateTime();
    const interval = setInterval(updateTime, 1000);
    return () => clearInterval(interval);
  }, []);

  // Professional status colors matching the EOC guideline
  let threatColorClass = "bg-[#2E7D32] text-white"; // Default: SUCCESS
  let threatLabel = "STANDARD MONITORING";
  
  if (globalThreatIndex > 60) {
    threatColorClass = "bg-[#D32F2F] text-white"; // CRITICAL: EMERGENCY RED
    threatLabel = "CRITICAL ALERT PHASE";
  } else if (globalThreatIndex > 35) {
    threatColorClass = "bg-[#ED6C02] text-white"; // ELEVATED: WARNING AMBER
    threatLabel = "ELEVATED VIGILANCE";
  } else if (globalThreatIndex > 20) {
    threatColorClass = "bg-[#0F4C81] text-white"; // MONITORED: WHO BLUE
    threatLabel = "ACTIVE SURVEILLANCE";
  }

  return (
    <header className="fixed top-4 left-4 right-4 z-50 flex flex-col gap-2 pointer-events-auto">
      {/* 1. Global Threat Command Banner */}
      <div className="w-full bg-white border border-slate-200 h-16 flex items-center justify-between px-6 rounded-lg shadow-md">
        
        {/* Left Side: WHO Identity & Sector Focus */}
        <div className="flex items-center gap-4">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded bg-[#0F4C81] flex items-center justify-center text-white">
              <Globe className="w-4 h-4" />
            </div>
            <div className="flex flex-col">
              <span className="font-bold text-xs text-[#0F4C81] tracking-wider uppercase font-mono">
                WHO EOC
              </span>
              <span className="text-[9px] font-bold text-slate-500 uppercase tracking-tight">
                Pandemic Intelligence
              </span>
            </div>
          </div>
          
          <div className="w-[1px] h-8 bg-slate-200" />

          {/* Sector focus */}
          <div className="flex flex-col text-[11px] leading-tight">
            <span className="text-slate-400 font-medium uppercase text-[9px] tracking-wider">Focus Sector</span>
            <span className="font-bold text-[#0F4C81] uppercase">
              {selectedCountryName} ({selectedCountryCode})
            </span>
          </div>
        </div>

        {/* Center: Global Threat Level & Telemetry Summary Block */}
        <div className="flex items-center gap-6">
          {/* Threat Level Badge */}
          <div className={`flex items-center gap-2 px-3 py-1 rounded text-[10px] font-bold tracking-wider ${threatColorClass}`}>
            <ShieldAlert className="w-3.5 h-3.5" />
            <span>
              {threatLabel} (IDX: {globalThreatIndex.toFixed(1)})
            </span>
          </div>

          {/* Telemetry Summary Stats (Top request requirements) */}
          <div className="hidden xl:flex items-center gap-5 text-[11px]">
            <div className="flex flex-col">
              <span className="text-slate-400 text-[9px] tracking-wider uppercase">Monitored</span>
              <span className="font-semibold text-slate-700">{countriesCount} Countries</span>
            </div>
            <div className="w-[1px] h-6 bg-slate-200" />
            
            <div className="flex flex-col">
              <span className="text-slate-400 text-[9px] tracking-wider uppercase">Verified Outbreaks</span>
              <span className="font-semibold text-slate-700">{verifiedOutbreaksCount} Active</span>
            </div>
            <div className="w-[1px] h-6 bg-slate-200" />
            
            <div className="flex flex-col">
              <span className="text-slate-400 text-[9px] tracking-wider uppercase">AI Confidence</span>
              <span className="font-semibold text-slate-700 text-[#0F4C81]">{aiConfidencePct}% Avg</span>
            </div>
            <div className="w-[1px] h-6 bg-slate-200" />
            
            <div className="flex flex-col">
              <span className="text-slate-400 text-[9px] tracking-wider uppercase">System Health</span>
              <span className="font-semibold text-[#2E7D32] flex items-center gap-1">
                <CheckCircle className="w-3 h-3 text-[#2E7D32]" /> 99.9%
              </span>
            </div>
          </div>
        </div>

        {/* Right Side: Navigation controls & clocks */}
        <div className="flex items-center gap-4">
          
          {/* Toggles Panel */}
          <div className="flex items-center gap-2">
            {/* Vaccine Intel Button */}
            <button
              onClick={onVaxIntelToggle}
              className={`h-8 px-3 rounded text-[10px] font-bold tracking-wider transition-all border ${
                showVaxIntel
                  ? "bg-[#0F4C81] border-[#0F4C81] text-white"
                  : "bg-[#F8FAFC] border-slate-200 text-slate-600 hover:bg-slate-100"
              }`}
              title="Toggle Vaccine Intelligence Overlays"
            >
              Vaccines
            </button>

            {/* Healthcare Capacity Button */}
            <button
              onClick={onHcIntelToggle}
              className={`h-8 px-3 rounded text-[10px] font-bold tracking-wider transition-all border ${
                showHcIntel
                  ? "bg-[#ED6C02] border-[#ED6C02] text-white"
                  : "bg-[#F8FAFC] border-slate-200 text-slate-600 hover:bg-slate-100"
              }`}
              title="Toggle Healthcare Capacity Overlay"
            >
              Capacity
            </button>

            {/* AI Advisor Button */}
            <button
              onClick={onAdvisorToggle}
              className={`h-8 px-3 rounded text-[10px] font-bold tracking-wider transition-all border ${
                showAdvisor
                  ? "bg-[#D32F2F] border-[#D32F2F] text-white"
                  : "bg-[#F8FAFC] border-slate-200 text-slate-600 hover:bg-slate-100"
              }`}
              title="Toggle AI Analyst Desk"
            >
              AI Analyst
            </button>
          </div>

          <div className="w-[1px] h-8 bg-slate-200" />

          {/* UTC Clock Block */}
          <div className="flex items-center gap-3.5 text-[11px] font-mono text-slate-600 shrink-0">
            <div className="flex items-center gap-1 text-slate-500">
              <Calendar className="w-3.5 h-3.5" />
              <span>{sysDate}</span>
            </div>
            <div className="flex items-center gap-1 font-bold text-[#0F4C81]">
              <Clock className="w-3.5 h-3.5" />
              <span>{utcTime}</span>
            </div>
          </div>
        </div>
      </div>

      {/* 2. Operational Marquee scrolling alarm feed */}
      <div className="w-full bg-slate-100 border border-slate-200 h-7 flex items-center overflow-hidden rounded-md text-[10px] text-slate-600 shadow-sm">
        <div className="px-3 bg-[#D32F2F] text-white font-bold flex items-center h-full gap-1 tracking-wider uppercase shrink-0 border-r border-[#D32F2F]/20">
          <Activity className="w-3 h-3 animate-pulse" />
          <span>EOC Alerts</span>
        </div>
        
        {/* Scrolling text marquee */}
        <div className="w-full relative overflow-hidden flex items-center h-full">
          <div className="absolute whitespace-nowrap animate-marquee flex gap-8 items-center pl-4 font-medium">
            {criticalAlerts.length > 0 ? (
              criticalAlerts.map((alert, idx) => (
                <span key={idx} className="flex items-center gap-1.5 text-slate-700">
                  <span className="w-1.5 h-1.5 bg-[#D32F2F] rounded-full" />
                  {alert.toUpperCase()}
                </span>
              ))
            ) : (
              <span className="text-slate-500 uppercase">Surveillance active: No critical containment issues reported. Status Nominal.</span>
            )}
          </div>
        </div>
      </div>

      {/* Custom Marquee CSS injection */}
      <style jsx>{`
        @keyframes marquee {
          0% { transform: translateX(100vw); }
          100% { transform: translateX(-100%); }
        }
        .animate-marquee {
          animation: marquee 28s linear infinite;
        }
      `}</style>
    </header>
  );
}
