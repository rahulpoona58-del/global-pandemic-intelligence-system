"use client";

import React, { useCallback, useEffect, useRef, useState, useMemo } from "react";
import { Globe, Layers, Minus, Plus, RotateCcw, ShieldAlert } from "lucide-react";
import type { CountryRecord } from "@/lib/api";

interface WorldMapProps {
  countries?: CountryRecord[];
  selectedCountryCode: string;
  onCountrySelect: (code: string) => void;
  countryThreatLevels: Record<string, string>;
  countryActiveCases: Record<string, number>;
  countryRiskScores?: Record<string, number>;
  threatFilter?: string;
  isLoading?: boolean;
}

type MapMetricMode = "ACTIVE_CASES" | "RISK_SCORE";

// Simplified coarse continental outlines (lon, lat) in degrees for dark navy EOC command backdrop
const CONTINENT_POLYGONS: Array<Array<[number, number]>> = [
  // North America
  [[-168, 65], [-160, 71], [-135, 69], [-125, 72], [-95, 74], [-78, 70], [-64, 62], [-54, 52], [-66, 44], [-75, 35], [-81, 25], [-89, 21], [-84, 10], [-78, 8], [-85, 11], [-94, 15], [-105, 19], [-112, 24], [-117, 32], [-124, 41], [-125, 49], [-135, 57], [-152, 60], [-165, 61]],
  // South America
  [[-80, 10], [-72, 12], [-62, 10], [-50, 1], [-35, -6], [-38, -15], [-42, -23], [-53, -34], [-64, -42], [-68, -54], [-74, -52], [-73, -40], [-71, -30], [-70, -18], [-77, -12], [-81, -5], [-79, 2]],
  // Europe
  [[-9, 37], [-9, 43], [-2, 44], [-4, 48], [2, 51], [8, 54], [9, 58], [5, 61], [15, 69], [28, 71], [42, 68], [56, 68], [58, 52], [44, 44], [36, 45], [29, 41], [23, 38], [18, 40], [12, 44], [7, 44], [3, 42], [-5, 36]],
  // UK & Ireland
  [[-6, 50], [-5, 58], [-1, 58], [1, 52]],
  // Africa
  [[-17, 15], [-13, 28], [-6, 36], [10, 37], [12, 33], [25, 32], [33, 31], [43, 12], [51, 12], [44, 2], [40, -11], [35, -24], [28, -33], [18, -35], [14, -22], [12, -12], [9, 4], [2, 6], [-8, 5], [-16, 11]],
  // Asia
  [[27, 41], [36, 36], [35, 30], [43, 13], [59, 22], [62, 25], [68, 23], [77, 8], [81, 16], [89, 22], [97, 16], [103, 2], [109, 12], [108, 21], [121, 24], [122, 32], [119, 39], [128, 36], [132, 43], [141, 53], [160, 60], [176, 66], [160, 70], [128, 73], [104, 77], [74, 72], [60, 69], [58, 52], [48, 46], [40, 42]],
  // Japan
  [[130, 32], [136, 34], [141, 38], [145, 44], [140, 43], [135, 36]],
  // Indonesia / SE Asia islands
  [[96, 5], [105, -6], [114, -8], [106, -3]],
  [[110, 1], [117, 6], [118, -2], [112, -3]],
  // Australia
  [[114, -22], [123, -16], [131, -12], [137, -15], [142, -11], [150, -22], [153, -29], [148, -38], [139, -36], [131, -32], [121, -34], [115, -34], [113, -26]],
  // Greenland
  [[-52, 60], [-42, 60], [-20, 74], [-28, 82], [-58, 80], [-66, 72]],
];

function getThreatColor(threatLevel: string, riskScore?: number): string {
  const level = (threatLevel || "").toUpperCase();
  if (level === "CRITICAL" || (riskScore !== undefined && riskScore >= 75)) return "#F43F5E"; // rose-500
  if (level === "HIGH" || (riskScore !== undefined && riskScore >= 55)) return "#F59E0B"; // amber-500
  if (level === "ELEVATED" || (riskScore !== undefined && riskScore >= 35)) return "#06B6D4"; // cyan-500
  return "#10B981"; // emerald-500
}

export default function WorldMap({
  countries = [],
  selectedCountryCode,
  onCountrySelect,
  countryThreatLevels,
  countryActiveCases,
  countryRiskScores = {},
  threatFilter = "ALL",
  isLoading = false,
}: WorldMapProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const mapContainerRef = useRef<HTMLDivElement | null>(null);
  const mapInstanceRef = useRef<any>(null);

  const [metricMode, setMetricMode] = useState<MapMetricMode>("ACTIVE_CASES");
  const [zoom, setZoom] = useState<number>(1);
  const [pan, setPan] = useState<{ x: number; y: number }>({ x: 0, y: 0 });
  const [hoveredCountry, setHoveredCountry] = useState<{
    code: string;
    name: string;
    cases: number;
    riskScore: number | null;
    threat: string;
    x: number;
    y: number;
  } | null>(null);
  const [pulsePhase, setPulsePhase] = useState<number>(0);

  const hasMapboxToken =
    typeof process !== "undefined" &&
    Boolean(process.env.NEXT_PUBLIC_MAPBOX_TOKEN && process.env.NEXT_PUBLIC_MAPBOX_TOKEN.startsWith("pk."));

  const visibleCountries = useMemo(() => {
    return countries.filter((c) => {
      if (threatFilter === "ALL") return true;
      const lvl = (countryThreatLevels[c.code] || "LOW").toUpperCase();
      return lvl === threatFilter.toUpperCase();
    });
  }, [countries, threatFilter, countryThreatLevels]);

  const maxCases = useMemo(() => {
    const vals = visibleCountries.map((c) => countryActiveCases[c.code] || 0);
    return Math.max(1000, ...vals);
  }, [visibleCountries, countryActiveCases]);

  // Subtle radar pulse animation for elevated/critical zones
  useEffect(() => {
    let raf: number;
    let last = performance.now();
    const tick = (now: number) => {
      if (now - last > 55) {
        setPulsePhase((p) => (p + 0.08) % (Math.PI * 2));
        last = now;
      }
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, []);

  // Optional Mapbox Dark GL mode if user provides a real token
  useEffect(() => {
    if (!hasMapboxToken || !mapContainerRef.current) return;
    let cancelled = false;

    const initMapbox = async () => {
      try {
        const mapboxgl = (await import("mapbox-gl")).default;
        mapboxgl.accessToken = process.env.NEXT_PUBLIC_MAPBOX_TOKEN || "";
        if (cancelled || !mapContainerRef.current) return;

        const map = new mapboxgl.Map({
          container: mapContainerRef.current,
          style: "mapbox://styles/mapbox/dark-v11",
          center: [12, 20],
          zoom: 1.5,
          projection: "naturalEarth" as any,
        });
        mapInstanceRef.current = map;

        map.on("load", () => {
          visibleCountries.forEach((c) => {
            const threat = countryThreatLevels[c.code] || "LOW";
            const risk = countryRiskScores[c.code];
            const color = getThreatColor(threat, risk);
            const el = document.createElement("button");
            el.type = "button";
            el.style.width = c.code === selectedCountryCode ? "16px" : "11px";
            el.style.height = c.code === selectedCountryCode ? "16px" : "11px";
            el.style.borderRadius = "9999px";
            el.style.backgroundColor = color;
            el.style.border = c.code === selectedCountryCode ? "2px solid #FFFFFF" : "1px solid #060D1A";
            el.style.cursor = "pointer";
            el.title = `${c.name} (${c.code})`;
            el.onclick = () => onCountrySelect(c.code);

            new mapboxgl.Marker(el).setLngLat([c.longitude, c.latitude]).addTo(map);
          });
        });
      } catch {
        // Fallback gracefully to canvas backdrop if WebGL context unavailable
      }
    };

    initMapbox();
    return () => {
      cancelled = true;
      if (mapInstanceRef.current) {
        mapInstanceRef.current.remove();
        mapInstanceRef.current = null;
      }
    };
  }, [hasMapboxToken, visibleCountries, selectedCountryCode, countryThreatLevels, countryRiskScores, onCountrySelect]);

  // Project lon/lat onto canvas dimensions
  const project = useCallback(
    (lon: number, lat: number, width: number, height: number) => {
      const cx = width / 2 + pan.x;
      const cy = height / 2 + pan.y;
      const x = cx + ((lon / 180) * (width * 0.46)) * zoom;
      const y = cy - ((lat / 90) * (height * 0.42)) * zoom;
      return { x, y };
    },
    [pan.x, pan.y, zoom]
  );

  // Draw Dark Navy Geopolitical EOC Map
  useEffect(() => {
    if (hasMapboxToken || !canvasRef.current) return;
    const canvas = canvasRef.current;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const dpr = typeof window !== "undefined" ? window.devicePixelRatio || 1 : 1;
    const rect = canvas.getBoundingClientRect();
    if (rect.width === 0 || rect.height === 0) return;

    canvas.width = rect.width * dpr;
    canvas.height = rect.height * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    const W = rect.width;
    const H = rect.height;

    // 1. Deep navy ocean gradient
    const bgGrad = ctx.createRadialGradient(W * 0.5, H * 0.45, 20, W * 0.5, H * 0.5, W * 0.7);
    bgGrad.addColorStop(0, "#0D1C34");
    bgGrad.addColorStop(1, "#050B16");
    ctx.fillStyle = bgGrad;
    ctx.fillRect(0, 0, W, H);

    // 2. Graticule lines (Lat / Lon grid)
    ctx.strokeStyle = "rgba(56, 189, 248, 0.08)";
    ctx.lineWidth = 1;
    for (let lon = -150; lon <= 150; lon += 30) {
      const p1 = project(lon, 85, W, H);
      const p2 = project(lon, -85, W, H);
      ctx.beginPath();
      ctx.moveTo(p1.x, p1.y);
      ctx.lineTo(p2.x, p2.y);
      ctx.stroke();
    }
    for (let lat = -60; lat <= 60; lat += 30) {
      const p1 = project(-180, lat, W, H);
      const p2 = project(180, lat, W, H);
      ctx.beginPath();
      ctx.moveTo(p1.x, p1.y);
      ctx.lineTo(p2.x, p2.y);
      ctx.stroke();
    }

    // Equator highlight
    ctx.strokeStyle = "rgba(6, 182, 212, 0.16)";
    ctx.setLineDash([4, 4]);
    const eq1 = project(-180, 0, W, H);
    const eq2 = project(180, 0, W, H);
    ctx.beginPath();
    ctx.moveTo(eq1.x, eq1.y);
    ctx.lineTo(eq2.x, eq2.y);
    ctx.stroke();
    ctx.setLineDash([]);

    // 3. Continent Landmasses
    ctx.fillStyle = "#13233E";
    ctx.strokeStyle = "#27416B";
    ctx.lineWidth = 1.1;
    CONTINENT_POLYGONS.forEach((poly) => {
      if (poly.length < 3) return;
      ctx.beginPath();
      poly.forEach(([lon, lat], idx) => {
        const pt = project(lon, lat, W, H);
        if (idx === 0) ctx.moveTo(pt.x, pt.y);
        else ctx.lineTo(pt.x, pt.y);
      });
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
    });

    // 4. Plot Dynamic Countries from Backend
    visibleCountries.forEach((country) => {
      const pt = project(country.longitude, country.latitude, W, H);
      const threat = (countryThreatLevels[country.code] || "LOW").toUpperCase();
      const cases = countryActiveCases[country.code] || 0;
      const riskScore = countryRiskScores[country.code];
      const color = getThreatColor(threat, riskScore);
      const isSelected = country.code === selectedCountryCode;

      let ratio = 0.25;
      if (metricMode === "ACTIVE_CASES") {
        ratio = cases > 0 ? Math.min(1, Math.sqrt(cases / maxCases)) : 0.15;
      } else if (riskScore !== undefined) {
        ratio = Math.min(1, Math.max(0.15, riskScore / 100));
      }

      const radius = 5 + ratio * 11;

      // Radar pulse ring on CRITICAL / HIGH or Selected country
      if (threat === "CRITICAL" || threat === "HIGH" || isSelected) {
        const pulse = ((pulsePhase / (Math.PI * 2)) * 18) % 18;
        ctx.beginPath();
        ctx.arc(pt.x, pt.y, radius + pulse, 0, Math.PI * 2);
        ctx.strokeStyle = isSelected
          ? `rgba(34, 211, 238, ${Math.max(0.05, 0.7 - pulse / 24)})`
          : `${color}55`;
        ctx.lineWidth = isSelected ? 2 : 1.25;
        ctx.stroke();
      }

      // Outer translucent aura
      ctx.beginPath();
      ctx.arc(pt.x, pt.y, radius * 1.45, 0, Math.PI * 2);
      ctx.fillStyle = `${color}28`;
      ctx.fill();

      // Core node
      ctx.beginPath();
      ctx.arc(pt.x, pt.y, radius, 0, Math.PI * 2);
      ctx.fillStyle = `${color}CC`;
      ctx.fill();
      ctx.lineWidth = isSelected ? 2.5 : 1.2;
      ctx.strokeStyle = isSelected ? "#FFFFFF" : "#060D1A";
      ctx.stroke();

      // ISO Label
      ctx.fillStyle = isSelected ? "#FFFFFF" : "#CBD5E1";
      ctx.font = `${isSelected ? "700" : "600"} 10px ui-monospace, SFMono-Regular, Menlo, monospace`;
      ctx.textAlign = "center";
      ctx.fillText(country.code, pt.x, pt.y - radius - 5);
    });
  }, [
    hasMapboxToken,
    visibleCountries,
    selectedCountryCode,
    countryThreatLevels,
    countryActiveCases,
    countryRiskScores,
    metricMode,
    zoom,
    pan,
    pulsePhase,
    maxCases,
    project,
  ]);

  const findCountryAtPoint = (clientX: number, clientY: number) => {
    const canvas = canvasRef.current;
    if (!canvas) return null;
    const rect = canvas.getBoundingClientRect();
    const x = clientX - rect.left;
    const y = clientY - rect.top;

    let closest: { country: CountryRecord; dist: number; px: number; py: number } | null = null;
    visibleCountries.forEach((country) => {
      const pt = project(country.longitude, country.latitude, rect.width, rect.height);
      const dist = Math.hypot(x - pt.x, y - pt.y);
      if (dist <= 20 && (!closest || dist < closest.dist)) {
        closest = { country, dist, px: pt.x, py: pt.y };
      }
    });
    return closest as { country: CountryRecord; dist: number; px: number; py: number } | null;
  };

  const handleCanvasMouseMove = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const match = findCountryAtPoint(e.clientX, e.clientY);
    if (!match) {
      setHoveredCountry(null);
      return;
    }
    const c = match.country;
    setHoveredCountry({
      code: c.code,
      name: c.name,
      cases: countryActiveCases[c.code] || 0,
      riskScore: countryRiskScores[c.code] ?? null,
      threat: (countryThreatLevels[c.code] || "LOW").toUpperCase(),
      x: match.px,
      y: match.py,
    });
  };

  const handleCanvasClick = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const match = findCountryAtPoint(e.clientX, e.clientY);
    if (match) {
      onCountrySelect(match.country.code);
    }
  };

  return (
    <div className="eoc-panel relative w-full h-[380px] sm:h-[440px] lg:h-[480px] overflow-hidden flex flex-col">
      {/* Map Top Controls Bar */}
      <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-2.5 border-b border-[#1E2E4A] bg-[#0B1526]/95 z-10">
        <div className="flex items-center gap-2">
          <Globe className="w-4 h-4 text-cyan-400" />
          <div>
            <h2 className="text-xs font-bold uppercase tracking-wider text-slate-100">
              Global Outbreak Surveillance Map
            </h2>
            <p className="text-[10px] text-slate-400">
              Showing {visibleCountries.length} monitored sectors
              {threatFilter !== "ALL" ? ` · Filter: ${threatFilter}` : ""}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          {/* Metric Mode Toggle */}
          <div className="flex items-center bg-[#060D1A] border border-[#1E2E4A] rounded-md p-0.5 text-[10px] font-bold">
            <button
              type="button"
              onClick={() => setMetricMode("ACTIVE_CASES")}
              className={`px-2.5 py-1 rounded transition-colors flex items-center gap-1 ${
                metricMode === "ACTIVE_CASES"
                  ? "bg-cyan-500/20 text-cyan-300 border border-cyan-500/40"
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              <Layers className="w-3 h-3" />
              Active Cases
            </button>
            <button
              type="button"
              onClick={() => setMetricMode("RISK_SCORE")}
              className={`px-2.5 py-1 rounded transition-colors flex items-center gap-1 ${
                metricMode === "RISK_SCORE"
                  ? "bg-amber-500/20 text-amber-300 border border-amber-500/40"
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              <ShieldAlert className="w-3 h-3" />
              Risk Score
            </button>
          </div>

          {/* Zoom Controls */}
          {!hasMapboxToken && (
            <div className="flex items-center gap-1 bg-[#060D1A] border border-[#1E2E4A] rounded-md p-0.5">
              <button
                type="button"
                aria-label="Zoom in"
                onClick={() => setZoom((z) => Math.min(2.6, +(z + 0.3).toFixed(2)))}
                className="p-1 text-slate-300 hover:text-cyan-300 hover:bg-[#111E33] rounded"
              >
                <Plus className="w-3.5 h-3.5" />
              </button>
              <button
                type="button"
                aria-label="Zoom out"
                onClick={() => setZoom((z) => Math.max(0.8, +(z - 0.3).toFixed(2)))}
                className="p-1 text-slate-300 hover:text-cyan-300 hover:bg-[#111E33] rounded"
              >
                <Minus className="w-3.5 h-3.5" />
              </button>
              <button
                type="button"
                aria-label="Reset map view"
                onClick={() => {
                  setZoom(1);
                  setPan({ x: 0, y: 0 });
                }}
                className="p-1 text-slate-300 hover:text-cyan-300 hover:bg-[#111E33] rounded"
              >
                <RotateCcw className="w-3.5 h-3.5" />
              </button>
            </div>
          )}
        </div>
      </div>

      {/* Map Viewport */}
      <div className="relative flex-1 w-full bg-[#050B16]">
        {isLoading ? (
          <div className="absolute inset-0 flex flex-col items-center justify-center gap-2 text-slate-400">
            <div className="w-8 h-8 rounded-full border-2 border-cyan-500/30 border-t-cyan-400 animate-spin" />
            <span className="text-xs font-mono uppercase tracking-wider">Loading geospatial telemetry...</span>
          </div>
        ) : visibleCountries.length === 0 ? (
          <div className="absolute inset-0 flex flex-col items-center justify-center gap-2 text-slate-400 px-6 text-center">
            <Globe className="w-8 h-8 text-slate-600" />
            <p className="text-xs font-semibold text-slate-300">
              No monitored sectors match the active threat filter ({threatFilter}).
            </p>
            <p className="text-[11px] text-slate-500">
              Reset the threat filter to ALL to display every reporting country.
            </p>
          </div>
        ) : hasMapboxToken ? (
          <div ref={mapContainerRef} className="w-full h-full" />
        ) : (
          <canvas
            ref={canvasRef}
            onMouseMove={handleCanvasMouseMove}
            onMouseLeave={() => setHoveredCountry(null)}
            onClick={handleCanvasClick}
            className="w-full h-full cursor-crosshair block"
          />
        )}

        {/* Hover Tooltip */}
        {hoveredCountry && !hasMapboxToken && (
          <div
            style={{
              left: Math.min(Math.max(12, hoveredCountry.x + 14), 520),
              top: Math.max(12, hoveredCountry.y - 44),
            }}
            className="pointer-events-none absolute z-20 bg-[#0B1526]/95 border border-cyan-500/40 rounded-lg px-3 py-2 shadow-2xl min-w-[170px]"
          >
            <div className="flex items-center justify-between gap-3">
              <span className="text-xs font-bold text-white">{hoveredCountry.name}</span>
              <span className="tech-mono text-[10px] px-1.5 py-0.5 rounded bg-[#111E33] text-cyan-300 border border-[#1E2E4A]">
                {hoveredCountry.code}
              </span>
            </div>
            <div className="mt-1.5 grid grid-cols-2 gap-2 text-[10px]">
              <div>
                <span className="text-slate-400 block">Active Cases</span>
                <span className="tech-mono font-bold text-slate-100">
                  {hoveredCountry.cases.toLocaleString()}
                </span>
              </div>
              <div>
                <span className="text-slate-400 block">Risk Score</span>
                <span className="tech-mono font-bold text-amber-300">
                  {hoveredCountry.riskScore !== null ? `${hoveredCountry.riskScore.toFixed(1)}/100` : "N/A"}
                </span>
              </div>
            </div>
            <div className="mt-1 text-[9px] font-bold uppercase tracking-wider text-slate-400">
              Threat: <span style={{ color: getThreatColor(hoveredCountry.threat) }}>{hoveredCountry.threat}</span> · Click to inspect
            </div>
          </div>
        )}

        {/* Legend Overlay */}
        <div className="absolute bottom-3 left-3 bg-[#060D1A]/90 border border-[#1E2E4A] rounded-md px-3 py-1.5 flex flex-wrap items-center gap-3 text-[10px] text-slate-300">
          <span className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-rose-500" /> Critical
          </span>
          <span className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-amber-500" /> High
          </span>
          <span className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-cyan-500" /> Elevated
          </span>
          <span className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-emerald-500" /> Low
          </span>
        </div>
      </div>
    </div>
  );
}
