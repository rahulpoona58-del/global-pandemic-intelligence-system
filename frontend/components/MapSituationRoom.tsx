"use client";

import React, { useState, useEffect } from "react";
import { Compass, Target, Crosshair, HelpCircle } from "lucide-react";
import { motion } from "framer-motion";

interface CountryPosition {
  code: string;
  name: string;
  x: number;  // SVG coordinate percentage (0-100)
  y: number;  // SVG coordinate percentage (0-100)
  lat: number;
  lng: number;
}

// Coordinate registries for our seeded country metrics
const COUNTRY_COORDINATES: CountryPosition[] = [
  { code: "USA", name: "United States", x: 20, y: 35, lat: 37.0902, lng: -95.7129 },
  { code: "BRA", name: "Brazil", x: 32, y: 68, lat: -14.2350, lng: -51.9253 },
  { code: "GBR", name: "United Kingdom", x: 46, y: 26, lat: 55.3781, lng: -3.4360 },
  { code: "DEU", name: "Germany", x: 50, y: 28, lat: 51.1657, lng: 10.4515 },
  { code: "ZAF", name: "South Africa", x: 54, y: 76, lat: -30.5595, lng: 22.9375 },
  { code: "IND", name: "India", x: 68, y: 44, lat: 20.5937, lng: 78.9629 },
  { code: "JPN", name: "Japan", x: 84, y: 36, lat: 36.2048, lng: 138.2529 },
  { code: "AUS", name: "Australia", x: 86, y: 78, lat: -25.2744, lng: 133.7751 },
];

interface MapSituationRoomProps {
  selectedCountryCode: string;
  onCountrySelect: (code: string, name: string) => void;
  countryThreatLevels: Record<string, string>; // Maps "USA" -> "CRITICAL", etc.
  countryActiveCases: Record<string, number>;  // Maps "USA" -> 120000, etc.
}

export default function MapSituationRoom({
  selectedCountryCode,
  onCountrySelect,
  countryThreatLevels,
  countryActiveCases
}: MapSituationRoomProps) {
  const [crosshairPos, setCrosshairPos] = useState({ x: 50, y: 50 });
  const [activeRadarSweep, setActiveRadarSweep] = useState<number>(0);

  // Periodic radar scan line sweeps
  useEffect(() => {
    const interval = setInterval(() => {
      setActiveRadarSweep(prev => (prev + 1) % 100);
    }, 150);
    return () => clearInterval(interval);
  }, []);

  const handleCountryClick = (country: CountryPosition) => {
    setCrosshairPos({ x: country.x, y: country.y });
    onCountrySelect(country.code, country.name);
  };

  // Determine threat color profile class
  const getThreatColors = (code: string) => {
    const level = countryThreatLevels[code] || "LOW";
    switch (level) {
      case "CRITICAL":
        return {
          fill: "rgba(244, 63, 94, 0.15)",
          stroke: "#f43f5e",
          glow: "rgba(244, 63, 94, 0.4)",
          ripple: "bg-emergency-red",
          text: "text-emergency-red"
        };
      case "HIGH":
        return {
          fill: "rgba(245, 158, 11, 0.15)",
          stroke: "#f59e0b",
          glow: "rgba(245, 158, 11, 0.4)",
          ripple: "bg-emergency-amber",
          text: "text-emergency-amber"
        };
      case "ELEVATED":
        return {
          fill: "rgba(234, 179, 8, 0.15)",
          stroke: "#eab308",
          glow: "rgba(234, 179, 8, 0.3)",
          ripple: "bg-emergency-yellow",
          text: "text-emergency-yellow"
        };
      default:
        return {
          fill: "rgba(16, 185, 129, 0.12)",
          stroke: "#10b981",
          glow: "rgba(16, 185, 129, 0.2)",
          ripple: "bg-emergency-green",
          text: "text-emergency-green"
        };
    }
  };

  return (
    <div className="absolute inset-0 z-10 w-full h-full bg-[#09090b] overflow-hidden cyber-grid flex items-center justify-center">
      
      {/* 1. FUTURISTIC BACKGROUND GRID & CONTINENTS SVG OUTLINES */}
      <svg 
        className="w-full h-full opacity-60 absolute"
        viewBox="0 0 100 100" 
        preserveAspectRatio="none"
      >
        {/* Longitudinal grid lines */}
        <line x1="20" y1="0" x2="20" y2="100" stroke="rgba(39, 39, 42, 0.2)" strokeWidth="0.1" />
        <line x1="40" y1="0" x2="40" y2="100" stroke="rgba(39, 39, 42, 0.2)" strokeWidth="0.1" />
        <line x1="60" y1="0" x2="60" y2="100" stroke="rgba(39, 39, 42, 0.2)" strokeWidth="0.1" />
        <line x1="80" y1="0" x2="80" y2="100" stroke="rgba(39, 39, 42, 0.2)" strokeWidth="0.1" />
        
        {/* Latitudinal grid lines */}
        <line x1="0" y1="25" x2="100" y2="25" stroke="rgba(39, 39, 42, 0.2)" strokeWidth="0.1" />
        <line x1="0" y1="50" x2="100" y2="50" stroke="rgba(39, 39, 42, 0.2)" strokeWidth="0.1" />
        <line x1="0" y1="75" x2="100" y2="75" stroke="rgba(39, 39, 42, 0.2)" strokeWidth="0.1" />

        {/* Global Operational Radar Sweep line */}
        <line 
          x1="0" 
          y1={activeRadarSweep} 
          x2="100" 
          y2={activeRadarSweep} 
          stroke="rgba(6, 182, 212, 0.08)" 
          strokeWidth="0.5" 
        />

        {/* Generic Cyber-projected geographic boundary rings to outline abstract continents */}
        {/* North America outline circle */}
        <circle cx="22" cy="35" r="16" fill="none" stroke="rgba(63, 63, 70, 0.15)" strokeWidth="0.25" strokeDasharray="2 4" />
        {/* South America outline circle */}
        <circle cx="34" cy="65" r="14" fill="none" stroke="rgba(63, 63, 70, 0.15)" strokeWidth="0.25" strokeDasharray="2 4" />
        {/* Europe outline circle */}
        <circle cx="48" cy="28" r="10" fill="none" stroke="rgba(63, 63, 70, 0.15)" strokeWidth="0.25" strokeDasharray="2 4" />
        {/* Africa outline circle */}
        <circle cx="53" cy="56" r="13" fill="none" stroke="rgba(63, 63, 70, 0.15)" strokeWidth="0.25" strokeDasharray="2 4" />
        {/* Asia outline circle */}
        <circle cx="68" cy="36" r="18" fill="none" stroke="rgba(63, 63, 70, 0.15)" strokeWidth="0.25" strokeDasharray="2 4" />
        {/* Australia outline circle */}
        <circle cx="84" cy="74" r="11" fill="none" stroke="rgba(63, 63, 70, 0.15)" strokeWidth="0.25" strokeDasharray="2 4" />
      </svg>

      {/* 2. CONCENTRIC pulsing outbreak ripple rings on active countries */}
      {COUNTRY_COORDINATES.map(country => {
        const colors = getThreatColors(country.code);
        const cases = countryActiveCases[country.code] || 0;
        const isActive = selectedCountryCode === country.code;

        // Size of the pulsating ripple correlates to active case volumes
        const rippleScale = Math.min(1.2, 0.5 + (cases / 200000.0));

        return (
          <div
            key={country.code}
            style={{ left: `${country.x}%`, top: `${country.y}%` }}
            className="absolute -translate-x-1/2 -translate-y-1/2 cursor-pointer z-20 group"
            onClick={() => handleCountryClick(country)}
          >
            {/* Pulsing Concentric Ripple Rings (Outbreak spread visuals) */}
            <div className="absolute -translate-x-1/2 -translate-y-1/2 pointer-events-none">
              <div 
                className={`w-12 h-12 rounded-full absolute -translate-x-1/2 -translate-y-1/2 animate-radar-pulse opacity-0 ${colors.ripple}`}
                style={{ transform: `scale(${rippleScale})` }}
              />
              {isActive && (
                <div 
                  className="w-16 h-16 rounded-full border border-cyber-400/50 absolute -translate-x-1/2 -translate-y-1/2 animate-ping"
                  style={{ animationDuration: "3s" }}
                />
              )}
            </div>

            {/* Core Glowing HUD Target Coordinate Spot */}
            <div 
              className="w-4 h-4 rounded-full border-2 flex items-center justify-center transition-all duration-300"
              style={{
                borderColor: colors.stroke,
                backgroundColor: isActive ? colors.stroke : colors.fill,
                boxShadow: `0 0 12px ${colors.glow}`
              }}
            >
              {isActive && <div className="w-1.5 h-1.5 bg-[#09090b] rounded-full" />}
            </div>

            {/* Floating Telemetry Text labels */}
            <div className="absolute left-6 -top-2 whitespace-nowrap bg-zinc-950/80 border border-zinc-800 px-2 py-0.5 rounded flex flex-col font-mono text-[9px] pointer-events-none opacity-80 group-hover:opacity-100 transition-opacity">
              <span className="font-bold text-zinc-200">
                {country.name.toUpperCase()}
              </span>
              <span className={`text-[8px] font-bold ${colors.text}`}>
                {countryThreatLevels[country.code] || "MONITORED"} {"//"} {cases.toLocaleString()} CAS
              </span>
            </div>
          </div>
        );
      })}

      {/* 3. TACTICAL RETICLE CROSSHAIR OVERLAY */}
      <div 
        style={{ left: `${crosshairPos.x}%`, top: `${crosshairPos.y}%` }}
        className="absolute -translate-x-1/2 -translate-y-1/2 z-30 pointer-events-none transition-all duration-700 ease-out"
      >
        <div className="relative">
          {/* Main cybernetic crosshair target lines */}
          <Crosshair className="w-12 h-12 text-cyber-400 animate-pulse glow-cyan" />
          
          {/* Concentric telemetry coordinates borders */}
          <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-8 h-8 border border-cyber-500/20 rounded-full border-dashed animate-spin" style={{ animationDuration: "12s" }} />
          
          {/* Laser targeting beam line */}
          <div className="absolute w-[1px] h-32 bg-gradient-to-b from-transparent via-cyber-400/35 to-transparent left-1/2 -translate-x-1/2 -top-16" />
          <div className="absolute h-[1px] w-32 bg-gradient-to-r from-transparent via-cyber-400/35 to-transparent top-1/2 -translate-y-1/2 -left-16" />
        </div>
      </div>

      {/* 4. LATITUDE & LONGITUDE GLOBAL COORDINATES HUD HUD FLOATER */}
      <div className="absolute bottom-20 left-4 z-40 glass-panel px-4 py-2.5 rounded-lg flex items-center gap-4 border-zinc-800/80 text-[10px] font-mono text-zinc-400 shadow-xl pointer-events-auto">
        <Compass className="w-4 h-4 text-cyber-500 animate-spin" style={{ animationDuration: "20s" }} />
        
        <div className="flex gap-4">
          <div className="flex flex-col">
            <span className="text-[8px] text-zinc-500 uppercase tracking-widest">EOC_TARGET_LAT</span>
            <span className="font-bold text-zinc-200">
              {COUNTRY_COORDINATES.find(c => c.code === selectedCountryCode)?.lat.toFixed(4) || "00.0000"}° N
            </span>
          </div>
          <div className="flex flex-col">
            <span className="text-[8px] text-zinc-500 uppercase tracking-widest">EOC_TARGET_LNG</span>
            <span className="font-bold text-zinc-200">
              {COUNTRY_COORDINATES.find(c => c.code === selectedCountryCode)?.lng.toFixed(4) || "00.0000"}° E
            </span>
          </div>
          <div className="flex flex-col">
            <span className="text-[8px] text-zinc-500 uppercase tracking-widest">MAP_PROJECTION</span>
            <span className="font-bold text-cyber-400 glow-cyan">CYBER_MERCATOR_1.2</span>
          </div>
        </div>
      </div>

      {/* Bottom Right operations summary instructions help badge */}
      <div className="absolute bottom-20 right-4 z-40 glass-panel px-3 py-1.5 rounded-lg flex items-center gap-2 border-zinc-800/80 text-[9px] font-mono text-zinc-500 tracking-wider shadow-xl pointer-events-auto hover:text-zinc-300 cursor-help">
        <HelpCircle className="w-3.5 h-3.5 text-cyber-500" />
        <span>CLICK TARGET RETICLE SPOTS TO INITIATE FULL TELEMETRY ZOOM IN</span>
      </div>
    </div>
  );
}
