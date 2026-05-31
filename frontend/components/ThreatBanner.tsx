"use client";

import React, { useState, useEffect } from "react";
import { ShieldAlert, Activity, Radio, Globe, Calendar, Clock, Shield, Cpu } from "lucide-react";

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
  onAdvisorToggle
}: ThreatBannerProps) {
  const [utcTime, setUtcTime] = useState<string>("");
  const [sysDate, setSysDate] = useState<string>("");

  useEffect(() => {
    const updateTime = () => {
      const now = new Date();
      // Format to UTC Military digital readouts: HH:MM:SS
      const hours = String(now.getUTCHours()).padStart(2, "0");
      const minutes = String(now.getUTCMinutes()).padStart(2, "0");
      const seconds = String(now.getUTCSeconds()).padStart(2, "0");
      setUtcTime(`${hours}:${minutes}:${seconds} UTC`);

      // Format Date: DD MMM YYYY
      const months = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"];
      const day = String(now.getUTCDate()).padStart(2, "0");
      const month = months[now.getUTCMonth()];
      const year = now.getUTCFullYear();
      setSysDate(`${day} ${month} ${year}`);
    };

    updateTime();
    const interval = setInterval(updateTime, 1000);
    return () => clearInterval(interval);
  }, []);

  // Determine threat level badge color dynamically based on vulnerability index
  let threatColor = "text-emergency-green border-emergency-green/30 bg-emergency-green/5";
  let threatLabel = "SECURE";
  
  if (globalThreatIndex > 60) {
    threatColor = "text-emergency-red border-emergency-red/40 bg-emergency-red/10 animate-alert-flash";
    threatLabel = "CRITICAL THREAT LEVEL";
  } else if (globalThreatIndex > 35) {
    threatColor = "text-emergency-amber border-emergency-amber/30 bg-emergency-amber/5";
    threatLabel = "ELEVATED ALERT LEVEL";
  } else if (globalThreatIndex > 20) {
    threatColor = "text-emergency-yellow border-emergency-yellow/30 bg-emergency-yellow/5";
    threatLabel = "MONITORED STATUS";
  }

  return (
    <header className="fixed top-3 left-4 right-4 z-50 flex flex-col gap-2">
      {/* 1. Primary Operations Command Banner */}
      <div className="w-full glass-panel h-14 flex items-center justify-between px-6 border-zinc-800/80 rounded-lg shadow-2xl">
        
        {/* Left Side: Sector Focus Telemetry */}
        <div className="flex items-center gap-4">
          <div className="flex items-center gap-2">
            <Globe className="w-5 h-5 text-cyber-400 animate-pulse" />
            <span className="tech-mono tracking-wider font-bold text-xs text-zinc-300">
              WHO_EOC // GLOBAL_PANDEMIC_ROOM
            </span>
          </div>
          
          {/* Vertical Divider */}
          <div className="w-[1px] h-6 bg-zinc-800" />

          {/* Active Sector Telemetry */}
          <div className="flex items-center gap-2 font-mono text-[10px]">
            <Radio className="w-3.5 h-3.5 text-cyber-500 animate-pulse" />
            <span className="text-zinc-400">
              SECTOR_FOCUS:{" "}
              <span className="text-cyan-400 font-bold glow-cyan uppercase">
                {selectedCountryName} ({selectedCountryCode})
              </span>
            </span>
          </div>
        </div>

        {/* Center: Global Threat Status Badge */}
        <div className={`flex items-center gap-3 border px-4 py-1.5 rounded text-[10.5px] font-mono tracking-widest ${threatColor}`}>
          <ShieldAlert className="w-4 h-4" />
          <span>
            {threatLabel} // VULNERABILITY_INDEX: {globalThreatIndex.toFixed(1)}
          </span>
        </div>

        {/* Right Side: Telemetry overlays controls & clocks */}
        <div className="flex items-center gap-6">
          
          {/* Toggles Panel */}
          <div className="hidden lg:flex items-center gap-3 text-xs font-mono">
            <div className="flex items-center gap-1.5 text-zinc-400 mr-2 text-[10px]">
              <Activity className="w-3.5 h-3.5 text-emergency-red" />
              <span>ACTIVE_HOTSPOTS: <span className="text-zinc-100 font-bold">{activeHotspotsCount}</span></span>
            </div>

            {/* Vaccine Intel Button */}
            <button
              onClick={onVaxIntelToggle}
              className={`h-7 px-2.5 rounded flex items-center gap-1.5 border font-mono text-[9px] font-bold tracking-widest transition-all ${
                showVaxIntel
                  ? "bg-cyber-500/20 border-cyber-500/50 text-cyber-400 font-bold glow-cyan"
                  : "bg-zinc-900 border-zinc-800 text-zinc-400 hover:text-zinc-200 hover:bg-zinc-800"
              }`}
              title="Toggle Vaccine Intelligence Overlays"
            >
              <Shield className="w-3 h-3" />
              <span>INTEL: VACCINES</span>
            </button>

            {/* Healthcare Capacity Button */}
            <button
              onClick={onHcIntelToggle}
              className={`h-7 px-2.5 rounded flex items-center gap-1.5 border font-mono text-[9px] font-bold tracking-widest transition-all ${
                showHcIntel
                  ? "bg-emergency-red/20 border-emergency-red/50 text-emergency-red font-bold glow-rose animate-pulse"
                  : "bg-zinc-900 border-zinc-800 text-zinc-400 hover:text-zinc-200 hover:bg-zinc-800"
              }`}
              title="Toggle Healthcare Capacity HUD"
            >
              <Activity className="w-3 h-3" />
              <span>INTEL: CAPACITY</span>
            </button>

            {/* AI Advisor Button */}
            <button
              onClick={onAdvisorToggle}
              className={`h-7 px-2.5 rounded flex items-center gap-1.5 border font-mono text-[9px] font-bold tracking-widest transition-all ${
                showAdvisor
                  ? "bg-cyber-500/20 border-cyber-500/50 text-cyber-400 font-bold glow-cyan animate-pulse"
                  : "bg-zinc-900 border-zinc-800 text-zinc-400 hover:text-zinc-200 hover:bg-zinc-800"
              }`}
              title="Toggle AI Pandemic Advisor chat terminal"
            >
              <Cpu className="w-3 h-3" />
              <span>ADVISOR: ON</span>
            </button>
          </div>

          {/* Vertical Divider */}
          <div className="hidden lg:block w-[1px] h-6 bg-zinc-800" />

          {/* UTC Clock Block */}
          <div className="flex items-center gap-4 tech-mono text-zinc-300 shrink-0">
            <div className="flex items-center gap-1.5 text-[10.5px] text-zinc-400">
              <Calendar className="w-3.5 h-3.5 text-cyber-400" />
              <span>{sysDate}</span>
            </div>
            <div className="flex items-center gap-1.5 text-xs font-bold text-cyber-400 glow-cyan">
              <Clock className="w-3.5 h-3.5" />
              <span>{utcTime}</span>
            </div>
          </div>
        </div>
      </div>

      {/* 2. Operational Marquee scrolling alarm feed */}
      <div className="w-full glass-panel h-6 flex items-center overflow-hidden border-t-0 border-zinc-900/60 rounded-md text-[9px] font-mono text-zinc-400">
        <div className="px-3 bg-emergency-red/20 text-emergency-red font-bold flex items-center h-full gap-1 tracking-widest uppercase shrink-0 border-r border-emergency-red/30">
          <Activity className="w-3 h-3 animate-alert-flash" />
          <span>ACTIVE_ALARMS</span>
        </div>
        
        {/* Scrolling text marquee */}
        <div className="w-full relative overflow-hidden flex items-center h-full">
          <div className="absolute whitespace-nowrap animate-marquee flex gap-8 items-center pl-4">
            {criticalAlerts.length > 0 ? (
              criticalAlerts.map((alert, idx) => (
                <span key={idx} className="flex items-center gap-2 text-zinc-300">
                  <span className="w-1.5 h-1.5 bg-emergency-red rounded-full animate-alert-flash" />
                  {alert.toUpperCase()}
                </span>
              ))
            ) : (
              <span className="text-zinc-500">NO ACTIVE ALARMS REPORTED // STANDBY STATUS GREEN</span>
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
          animation: marquee 25s linear infinite;
        }
      `}</style>
    </header>
  );
}
