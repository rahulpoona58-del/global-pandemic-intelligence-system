"use client";

import React, { useState, useEffect } from "react";
import { ShieldAlert, Globe, Calendar, Clock, RefreshCw, Database, HeartPulse, Shield, Cpu } from "lucide-react";

interface ThreatBannerProps {
  selectedCountryName: string;
  selectedCountryCode: string;
  globalThreatIndex: number;
  activeHotspotsCount: number;
  monitoredCountriesCount: number;
  activeAlertsCount: number;
  availableSourcesCount: number;
  totalSourcesCount: number;
  lastUpdatedTimestamp: string | null;
  showVaxIntel: boolean;
  onVaxIntelToggle: () => void;
  showHcIntel: boolean;
  onHcIntelToggle: () => void;
  showAdvisor: boolean;
  onAdvisorToggle: () => void;
  showSourcesDrawer: boolean;
  onSourcesToggle: () => void;
  onRefreshAll?: () => void;
  isRefreshing?: boolean;
}

export default function ThreatBanner({
  selectedCountryName,
  selectedCountryCode,
  globalThreatIndex,
  activeHotspotsCount,
  monitoredCountriesCount,
  activeAlertsCount,
  availableSourcesCount,
  totalSourcesCount,
  lastUpdatedTimestamp,
  showVaxIntel,
  onVaxIntelToggle,
  showHcIntel,
  onHcIntelToggle,
  showAdvisor,
  onAdvisorToggle,
  showSourcesDrawer,
  onSourcesToggle,
  onRefreshAll,
  isRefreshing = false,
}: ThreatBannerProps) {
  const [utcTime, setUtcTime] = useState<string>("");
  const [sysDate, setSysDate] = useState<string>("");

  useEffect(() => {
    const updateTime = () => {
      const now = new Date();
      setUtcTime(
        `${String(now.getUTCHours()).padStart(2, "0")}:${String(now.getUTCMinutes()).padStart(2, "0")}:${String(
          now.getUTCSeconds()
        ).padStart(2, "0")} UTC`
      );
      const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
      setSysDate(`${String(now.getUTCDate()).padStart(2, "0")} ${months[now.getUTCMonth()]} ${now.getUTCFullYear()}`);
    };
    updateTime();
    const interval = setInterval(updateTime, 1000);
    return () => clearInterval(interval);
  }, []);

  let threatColorClass = "bg-emerald-500/15 border-emerald-500/40 text-emerald-300";
  let threatLabel = "STANDARD MONITORING";
  if (globalThreatIndex > 60) {
    threatColorClass = "bg-rose-500/20 border-rose-500/50 text-rose-300";
    threatLabel = "CRITICAL ALERT";
  } else if (globalThreatIndex > 35) {
    threatColorClass = "bg-amber-500/20 border-amber-500/50 text-amber-300";
    threatLabel = "ELEVATED VIGILANCE";
  } else if (globalThreatIndex > 20) {
    threatColorClass = "bg-sky-500/20 border-sky-500/50 text-sky-300";
    threatLabel = "ACTIVE SURVEILLANCE";
  }

  return (
    <header className="sticky top-0 z-40 w-full bg-[#071021]/95 backdrop-blur-md border-b border-[#1E2E4A] px-4 lg:px-6 py-3">
      <div className="max-w-[1720px] mx-auto flex flex-wrap items-center justify-between gap-3">
        {/* Left: WHO EOC Identity & Focus Sector */}
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-lg bg-sky-500/15 border border-sky-400/30 flex items-center justify-center shrink-0">
            <Globe className="w-5 h-5 text-sky-400" />
          </div>
          <div className="flex flex-col">
            <span className="font-bold text-xs text-slate-100 tracking-wider uppercase tech-mono">
              WHO EOC // GLOBAL COMMAND
            </span>
            <span className="text-[10px] font-medium text-slate-400 uppercase tracking-tight">
              Focus Sector:{" "}
              <strong className="text-sky-400">
                {selectedCountryName} ({selectedCountryCode})
              </strong>
            </span>
          </div>
        </div>

        {/* Center: Live Telemetry Summary Badges (Zero Hardcoded Stats) */}
        <div className="flex flex-wrap items-center gap-3">
          <div className={`flex items-center gap-1.5 px-2.5 py-1 rounded-md border text-[10px] font-bold tracking-wider tech-mono ${threatColorClass}`}>
            <ShieldAlert className="w-3.5 h-3.5" />
            <span>
              {threatLabel} ({globalThreatIndex.toFixed(1)})
            </span>
          </div>

          <div className="hidden xl:flex items-center gap-4 text-[11px] bg-[#0B1526] border border-[#1E2E4A] rounded-lg px-3 py-1.5">
            <div>
              <span className="text-slate-500 text-[9px] uppercase block">Countries</span>
              <span className="font-bold text-slate-200 tech-mono">{monitoredCountriesCount} Tracked</span>
            </div>
            <div className="w-px h-6 bg-[#1E2E4A]" />
            <div>
              <span className="text-slate-500 text-[9px] uppercase block">Hotspots</span>
              <span className="font-bold text-amber-300 tech-mono">{activeHotspotsCount} Elevated</span>
            </div>
            <div className="w-px h-6 bg-[#1E2E4A]" />
            <div>
              <span className="text-slate-500 text-[9px] uppercase block">Active Alerts</span>
              <span className="font-bold text-rose-300 tech-mono">{activeAlertsCount} Open</span>
            </div>
            <div className="w-px h-6 bg-[#1E2E4A]" />
            <div>
              <span className="text-slate-500 text-[9px] uppercase block">Data Sources</span>
              <span className="font-bold text-emerald-300 tech-mono">
                {availableSourcesCount}/{totalSourcesCount} Available
              </span>
            </div>
          </div>
        </div>

        {/* Right: Quick Panel Triggers & UTC Clock */}
        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={onVaxIntelToggle}
            className={`h-8 px-2.5 rounded-lg text-[10px] font-bold uppercase tracking-wider border flex items-center gap-1.5 transition-all ${
              showVaxIntel
                ? "bg-sky-600 border-sky-500 text-white"
                : "bg-[#0B1526] border-[#1E2E4A] text-slate-300 hover:border-sky-400/50"
            }`}
          >
            <Shield className="w-3.5 h-3.5" />
            <span>Vaccines</span>
          </button>

          <button
            onClick={onHcIntelToggle}
            className={`h-8 px-2.5 rounded-lg text-[10px] font-bold uppercase tracking-wider border flex items-center gap-1.5 transition-all ${
              showHcIntel
                ? "bg-amber-600 border-amber-500 text-white"
                : "bg-[#0B1526] border-[#1E2E4A] text-slate-300 hover:border-amber-400/50"
            }`}
          >
            <HeartPulse className="w-3.5 h-3.5" />
            <span>Capacity</span>
          </button>

          <button
            onClick={onSourcesToggle}
            className={`h-8 px-2.5 rounded-lg text-[10px] font-bold uppercase tracking-wider border flex items-center gap-1.5 transition-all ${
              showSourcesDrawer
                ? "bg-emerald-600 border-emerald-500 text-white"
                : "bg-[#0B1526] border-[#1E2E4A] text-slate-300 hover:border-emerald-400/50"
            }`}
          >
            <Database className="w-3.5 h-3.5" />
            <span>Sources</span>
          </button>

          <button
            onClick={onAdvisorToggle}
            className={`h-8 px-2.5 rounded-lg text-[10px] font-bold uppercase tracking-wider border flex items-center gap-1.5 transition-all ${
              showAdvisor
                ? "bg-rose-600 border-rose-500 text-white"
                : "bg-[#0B1526] border-[#1E2E4A] text-slate-300 hover:border-rose-400/50"
            }`}
          >
            <Cpu className="w-3.5 h-3.5" />
            <span>AI Advisor</span>
          </button>

          {onRefreshAll && (
            <button
              onClick={onRefreshAll}
              disabled={isRefreshing}
              className="h-8 w-8 rounded-lg bg-[#0B1526] border border-[#1E2E4A] hover:border-sky-400/50 text-slate-300 flex items-center justify-center"
              title="Refresh Telemetry"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${isRefreshing ? "animate-spin text-sky-400" : ""}`} />
            </button>
          )}

          <div className="hidden 2xl:flex items-center gap-2.5 text-[10px] tech-mono text-slate-400 border-l border-[#1E2E4A] pl-3 ml-1">
            <span className="flex items-center gap-1">
              <Calendar className="w-3 h-3 text-sky-400" /> {sysDate}
            </span>
            <span className="flex items-center gap-1 text-slate-200 font-bold">
              <Clock className="w-3 h-3 text-sky-400" /> {utcTime}
            </span>
            {lastUpdatedTimestamp && (
              <span className="text-[9px] text-emerald-400">
                SYNC: {lastUpdatedTimestamp.slice(0, 10)}
              </span>
            )}
          </div>
        </div>
      </div>
    </header>
  );
}
