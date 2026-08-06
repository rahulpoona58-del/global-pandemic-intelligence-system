"use client";

import React, { useEffect, useRef, useState } from "react";
import { Globe, ShieldAlert, Crosshair, ZoomIn, ZoomOut } from "lucide-react";
import mapboxgl from "mapbox-gl";
import "mapbox-gl/dist/mapbox-gl.css";

interface WorldMapProps {
  selectedCountryCode: string;
  onCountrySelect: (code: string) => void;
  countryThreatLevels: Record<string, string>; // "LOW" | "ELEVATED" | "HIGH" | "CRITICAL"
  countryActiveCases: Record<string, number>;
}

interface CountryCoordinate {
  code: string;
  name: string;
  lat: number;
  lng: number;
  x?: number; // Mercator projected fallback positions
  y?: number;
}

const COUNTRY_COORDINATES: CountryCoordinate[] = [
  { code: "USA", name: "United States", lat: 37.0902, lng: -95.7129 },
  { code: "IND", name: "India", lat: 20.5937, lng: 78.9629 },
  { code: "GBR", name: "United Kingdom", lat: 55.3781, lng: -3.4360 },
  { code: "DEU", name: "Germany", lat: 51.1657, lng: 10.4515 },
  { code: "CHN", name: "China", lat: 35.8617, lng: 104.1954 },
  { code: "BRA", name: "Brazil", lat: -14.2350, lng: -51.9253 },
  { code: "JPN", name: "Japan", lat: 36.2048, lng: 138.2529 },
  { code: "AUS", name: "Australia", lat: -25.2744, lng: 133.7751 },
];

const TRANSMISSION_VECTORS = [
  { from: "CHN", to: "USA" },
  { from: "IND", to: "GBR" },
  { from: "BRA", to: "DEU" },
  { from: "BRA", to: "USA" },
  { from: "IND", to: "JPN" },
  { from: "CHN", to: "AUS" },
];

export default function WorldMap({
  selectedCountryCode,
  onCountrySelect,
  countryThreatLevels,
  countryActiveCases
}: WorldMapProps) {
  const mapContainerRef = useRef<HTMLDivElement | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [hoveredCode, setHoveredCode] = useState<string | null>(null);
  const [isMapboxLoaded, setIsMapboxLoaded] = useState<boolean>(false);
  const [zoomLevel, setZoomLevel] = useState<number>(1.0);

  // Projection math for the high-end fallback canvas GIS map
  const getScreenCoordinates = (lat: number, lng: number, width: number, height: number) => {
    const x = (lng + 180) * (width / 360);
    const latRad = (lat * Math.PI) / 180;
    const mercN = Math.log(Math.tan(Math.PI / 4 + latRad / 2));
    const y = height / 2 - (width * mercN) / (2 * Math.PI);
    
    // Applying zoom adjustments
    const mapScale = 0.85 * zoomLevel;
    const scaledX = (x - width / 2) * mapScale + width / 2;
    const scaledY = (y - height / 2) * mapScale + height / 2 + 10;

    return { x: scaledX, y: scaledY };
  };

  // 1. Try mounting Mapbox GL Map
  useEffect(() => {
    if (!mapContainerRef.current) return;
    
    // Fallback if token is unset or fails
    const token = process.env.NEXT_PUBLIC_MAPBOX_ACCESS_TOKEN;
    if (!token) {
      setIsMapboxLoaded(false);
      return;
    }

    mapboxgl.accessToken = token;
    
    try {
      const map = new mapboxgl.Map({
        container: mapContainerRef.current,
        style: "mapbox://styles/mapbox/light-v11", // Professional GIS light style
        center: [10.0, 30.0],
        zoom: 1.5,
        projection: "globe"
      });

      map.on("load", () => {
        setIsMapboxLoaded(true);
        
        // Add coordinates as markers/sources
        COUNTRY_COORDINATES.forEach(country => {
          const el = document.createElement("div");
          el.className = "custom-mapbox-marker";
          el.style.width = "16px";
          el.style.height = "16px";
          el.style.borderRadius = "50%";
          
          const cases = countryActiveCases[country.code] || 0;
          const threat = countryThreatLevels[country.code] || "LOW";
          let color = "#2E7D32"; // Success green
          if (threat === "CRITICAL") color = "#D32F2F"; // Emergency red
          else if (threat === "HIGH") color = "#ED6C02"; // Warning orange

          el.style.backgroundColor = color;
          el.style.border = "2px solid white";
          el.style.boxShadow = "0 2px 4px rgba(0,0,0,0.15)";
          el.style.cursor = "pointer";

          el.addEventListener("click", () => {
            onCountrySelect(country.code);
          });

          new mapboxgl.Marker(el)
            .setLngLat([country.lng, country.lat])
            .setPopup(
              new mapboxgl.Popup({ offset: 10 }).setHTML(
                `<div class="text-xs">
                  <h3 class="font-bold text-slate-800">${country.name}</h3>
                  <p class="text-slate-500 font-medium">Cases: ${cases.toLocaleString()}</p>
                  <p class="text-slate-400 font-medium font-mono text-[9px]">Threat: ${threat}</p>
                 </div>`
              )
            )
            .addTo(map);
        });
      });

      return () => map.remove();
    } catch (e) {
      console.warn("Mapbox GL initialization bypassed, loading EOC vector engine:", e);
      setIsMapboxLoaded(false);
    }
  }, [countryThreatLevels, countryActiveCases, onCountrySelect]);

  // 2. High-Trust Fallback Canvas Map Render Engine (For tokenless/offline setups)
  useEffect(() => {
    if (isMapboxLoaded) return;

    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    let animationId: number;
    let pulseTime = 0;

    const render = () => {
      const width = (canvas.width = canvas.parentElement?.clientWidth || window.innerWidth);
      const height = (canvas.height = canvas.parentElement?.clientHeight || window.innerHeight);

      ctx.clearRect(0, 0, width, height);

      // Clean background grid (subtle slate guidelines)
      ctx.strokeStyle = "#F1F5F9";
      ctx.lineWidth = 1;
      for (let x = 0; x < width; x += 80) {
        ctx.beginPath();
        ctx.moveTo(x, 0);
        ctx.lineTo(x, height);
        ctx.stroke();
      }
      for (let y = 0; y < height; y += 80) {
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(width, y);
        ctx.stroke();
      }

      // Map positions mapping
      const mappedCountries = COUNTRY_COORDINATES.map((c) => {
        const coords = getScreenCoordinates(c.lat, c.lng, width, height);
        return { ...c, x: coords.x, y: coords.y };
      });

      // Draw Vector Transmission Arcs (GIS lines, no glow/neon)
      pulseTime += 0.012;
      ctx.lineWidth = 1.25;
      TRANSMISSION_VECTORS.forEach((arc) => {
        const fromC = mappedCountries.find((c) => c.code === arc.from);
        const toC = mappedCountries.find((c) => c.code === arc.to);

        if (fromC?.x && fromC?.y && toC?.x && toC?.y) {
          const midX = (fromC.x + toC.x) / 2;
          const midY = (fromC.y + toC.y) / 2 - 60 * zoomLevel;

          ctx.strokeStyle = "rgba(15, 76, 129, 0.25)"; // WHO Blue path
          ctx.beginPath();
          ctx.moveTo(fromC.x, fromC.y);
          ctx.quadraticCurveTo(midX, midY, toC.x, toC.y);
          ctx.stroke();

          // Transit indicator dot
          const t = (pulseTime + (arc.from.charCodeAt(0) * 0.15)) % 1;
          const px = (1 - t) * (1 - t) * fromC.x + 2 * (1 - t) * t * midX + t * t * toC.x;
          const py = (1 - t) * (1 - t) * fromC.y + 2 * (1 - t) * t * midY + t * t * toC.y;

          ctx.fillStyle = "#0F4C81";
          ctx.beginPath();
          ctx.arc(px, py, 2.5, 0, 2 * Math.PI);
          ctx.fill();
        }
      });

      // Draw Countries epicenters & threat areas
      mappedCountries.forEach((c) => {
        if (!c.x || !c.y) return;

        const threat = countryThreatLevels[c.code] || "LOW";
        const cases = countryActiveCases[c.code] || 0;

        let color = "#2E7D32"; // Success
        let shade = "rgba(46, 125, 50, 0.08)";
        if (threat === "CRITICAL") {
          color = "#D32F2F"; // Emergency
          shade = "rgba(211, 47, 47, 0.12)";
        } else if (threat === "HIGH" || threat === "ELEVATED") {
          color = "#ED6C02"; // Warning
          shade = "rgba(237, 108, 2, 0.1)";
        }

        const isSelected = selectedCountryCode === c.code;
        const isHovered = hoveredCode === c.code;
        const baseRadius = Math.max(12, Math.min(38, Math.sqrt(cases) / 5)) * zoomLevel;

        // selection ring target reticle (No neon)
        if (isSelected) {
          ctx.strokeStyle = "#0F4C81";
          ctx.lineWidth = 1.5;
          ctx.beginPath();
          ctx.arc(c.x, c.y, baseRadius + 6, 0, 2 * Math.PI);
          ctx.stroke();

          ctx.beginPath();
          ctx.moveTo(c.x - baseRadius - 10, c.y);
          ctx.lineTo(c.x - baseRadius - 3, c.y);
          ctx.moveTo(c.x + baseRadius + 3, c.y);
          ctx.lineTo(c.x + baseRadius + 10, c.y);
          ctx.moveTo(c.x, c.y - baseRadius - 10);
          ctx.lineTo(c.x, c.y - baseRadius - 3);
          ctx.moveTo(c.x, c.y + baseRadius + 3);
          ctx.lineTo(c.x, c.y + baseRadius + 10);
          ctx.stroke();
        }

        // Background boundary fill
        ctx.fillStyle = shade;
        ctx.beginPath();
        ctx.arc(c.x, c.y, baseRadius, 0, 2 * Math.PI);
        ctx.fill();

        // Epicenter dot
        ctx.fillStyle = isHovered ? "#000000" : color;
        ctx.beginPath();
        ctx.arc(c.x, c.y, isSelected || isHovered ? 5.5 : 4, 0, 2 * Math.PI);
        ctx.fill();

        // Labels
        ctx.fillStyle = isSelected ? "#0F4C81" : "#1E293B";
        ctx.font = "bold 9px 'JetBrains Mono', monospace";
        ctx.fillText(c.code, c.x + baseRadius + 4, c.y - 3);

        ctx.fillStyle = "#64748B";
        ctx.font = "8px 'JetBrains Mono', monospace";
        ctx.fillText(`${cases.toLocaleString()} ACT`, c.x + baseRadius + 4, c.y + 7);
      });

      animationId = requestAnimationFrame(render);
    };

    render();

    return () => {
      cancelAnimationFrame(animationId);
    };
  }, [selectedCountryCode, countryThreatLevels, countryActiveCases, hoveredCode, isMapboxLoaded, zoomLevel]);

  const handleCanvasClick = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    const clickX = e.clientX - rect.left;
    const clickY = e.clientY - rect.top;

    const width = canvas.width;
    const height = canvas.height;

    for (const c of COUNTRY_COORDINATES) {
      const coords = getScreenCoordinates(c.lat, c.lng, width, height);
      const distance = Math.sqrt((clickX - coords.x) ** 2 + (clickY - coords.y) ** 2);
      const cases = countryActiveCases[c.code] || 0;
      const baseRadius = Math.max(15, Math.min(45, Math.sqrt(cases) / 5)) * zoomLevel;

      if (distance < baseRadius + 8) {
        onCountrySelect(c.code);
        break;
      }
    }
  };

  const handleCanvasMouseMove = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    const mouseX = e.clientX - rect.left;
    const mouseY = e.clientY - rect.top;

    const width = canvas.width;
    const height = canvas.height;

    let hovered: string | null = null;
    for (const c of COUNTRY_COORDINATES) {
      const coords = getScreenCoordinates(c.lat, c.lng, width, height);
      const distance = Math.sqrt((mouseX - coords.x) ** 2 + (mouseY - coords.y) ** 2);
      const cases = countryActiveCases[c.code] || 0;
      const baseRadius = Math.max(15, Math.min(45, Math.sqrt(cases) / 5)) * zoomLevel;

      if (distance < baseRadius + 8) {
        hovered = c.code;
        break;
      }
    }
    setHoveredCode(hovered);
  };

  const handleZoom = (direction: "in" | "out") => {
    setZoomLevel(prev => {
      if (direction === "in") return Math.min(2.5, prev + 0.15);
      return Math.max(0.6, prev - 0.15);
    });
  };

  return (
    <div className="absolute inset-0 z-0 bg-[#F1F5F9]">
      {/* Map Container */}
      <div ref={mapContainerRef} className="w-full h-full" style={{ display: isMapboxLoaded ? "block" : "none" }} />
      
      {/* Fallback GIS engine */}
      {!isMapboxLoaded && (
        <div className="relative w-full h-full flex items-center justify-center">
          <canvas
            ref={canvasRef}
            onClick={handleCanvasClick}
            onMouseMove={handleCanvasMouseMove}
            className="w-full h-full block cursor-crosshair"
          />

          {/* Floating UI controls for fallback GIS */}
          <div className="absolute bottom-20 right-4 flex flex-col gap-2 z-10">
            <button
              onClick={() => handleZoom("in")}
              className="w-8 h-8 rounded bg-white border border-slate-200 shadow flex items-center justify-center hover:bg-slate-50 text-slate-600"
              title="Zoom In"
            >
              <ZoomIn className="w-4 h-4" />
            </button>
            <button
              onClick={() => handleZoom("out")}
              className="w-8 h-8 rounded bg-white border border-slate-200 shadow flex items-center justify-center hover:bg-slate-50 text-slate-600"
              title="Zoom Out"
            >
              <ZoomOut className="w-4 h-4" />
            </button>
          </div>

          <div className="absolute bottom-20 left-4 bg-white/90 border border-slate-200 px-3 py-1.5 rounded shadow text-[9px] font-mono text-slate-500 uppercase flex items-center gap-2">
            <Globe className="w-3.5 h-3.5 text-[#0F4C81] animate-spin-slow" />
            <span>GIS Map Scale Grid: Enabled</span>
          </div>
        </div>
      )}
    </div>
  );
}
