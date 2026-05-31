"use client";

import React, { useEffect, useRef, useState } from "react";
import { Globe, Crosshair, HelpCircle, ShieldAlert } from "lucide-react";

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
  x?: number; // Calculated screen positions
  y?: number;
}

// Coordinates mapping standard countries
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

// Arcs representing pathogen transit vectors
const VECTOR_ARCS = [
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
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [hoveredCode, setHoveredCode] = useState<string | null>(null);

  // Projection math converting lat/lng to screen coordinates (Mercator)
  const getScreenCoordinates = (lat: number, lng: number, width: number, height: number) => {
    // Standard Mercator projection calculations
    const x = (lng + 180) * (width / 360);
    const latRad = (lat * Math.PI) / 180;
    const mercN = Math.log(Math.tan(Math.PI / 4 + latRad / 2));
    const y = height / 2 - (width * mercN) / (2 * Math.PI);
    
    // Scale and center mapping
    const mapScale = 0.8;
    const scaledX = (x - width / 2) * mapScale + width / 2;
    const scaledY = (y - height / 2) * mapScale + height / 2 + 30; // slightly shifted down

    return { x: scaledX, y: scaledY };
  };

  useEffect(() => {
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

      // 1. Draw High-Tech Vector Radar Rings
      ctx.strokeStyle = "rgba(6, 182, 212, 0.05)";
      ctx.lineWidth = 1;
      for (let r = 100; r < width; r += 150) {
        ctx.beginPath();
        ctx.arc(width / 2, height / 2, r, 0, 2 * Math.PI);
        ctx.stroke();
      }

      // Draw concentric radar crosshair lines
      ctx.beginPath();
      ctx.moveTo(width / 2, 0);
      ctx.lineTo(width / 2, height);
      ctx.moveTo(0, height / 2);
      ctx.lineTo(width, height / 2);
      ctx.stroke();

      // Update positions dynamically
      const mappedCountries = COUNTRY_COORDINATES.map((c) => {
        const coords = getScreenCoordinates(c.lat, c.lng, width, height);
        return { ...c, x: coords.x, y: coords.y };
      });

      // 2. Draw Vector Outbreak Transmission Arcs (Bezier curves)
      pulseTime += 0.015;
      ctx.lineWidth = 1.5;
      
      VECTOR_ARCS.forEach((arc) => {
        const fromCountry = mappedCountries.find((c) => c.code === arc.from);
        const toCountry = mappedCountries.find((c) => c.code === arc.to);

        if (fromCountry && toCountry && fromCountry.x && fromCountry.y && toCountry.x && toCountry.y) {
          const fromX = fromCountry.x;
          const fromY = fromCountry.y;
          const toX = toCountry.x;
          const toY = toCountry.y;

          // Compute control point for curved arc
          const midX = (fromX + toX) / 2;
          const midY = (fromY + toY) / 2 - 80; // arc height offset

          // Gradient for the Bezier arc
          const grad = ctx.createLinearGradient(fromX, fromY, toX, toY);
          grad.addColorStop(0, "rgba(244, 63, 94, 0.45)"); // Rose
          grad.addColorStop(1, "rgba(6, 182, 212, 0.1)");  // Cyan

          ctx.strokeStyle = grad;
          ctx.beginPath();
          ctx.moveTo(fromX, fromY);
          ctx.quadraticCurveTo(midX, midY, toX, toY);
          ctx.stroke();

          // Animate transmission packet along the arc
          const t = (pulseTime + (arc.from.charCodeAt(0) * 0.1)) % 1;
          
          // Calculate quadratic Bezier position at t
          const packetX = (1 - t) * (1 - t) * fromX + 2 * (1 - t) * t * midX + t * t * toX;
          const packetY = (1 - t) * (1 - t) * fromY + 2 * (1 - t) * t * midY + t * t * toY;

          ctx.fillStyle = "#f43f5e";
          ctx.beginPath();
          ctx.arc(packetX, packetY, 3, 0, 2 * Math.PI);
          ctx.shadowBlur = 8;
          ctx.shadowColor = "#f43f5e";
          ctx.fill();
          ctx.shadowBlur = 0; // reset
        }
      });

      // 3. Draw Country Threat Boundaries and concentric hotspot pulses
      mappedCountries.forEach((c) => {
        if (!c.x || !c.y) return;

        const threat = countryThreatLevels[c.code] || "LOW";
        const cases = countryActiveCases[c.code] || 0;

        // Set colors dynamically based on threat levels (Green=Low, Yellow=Monitored, Amber=High, Red=Critical)
        let color = "#10b981"; // Emerald-500
        let glow = "rgba(16, 185, 129, 0.25)";
        if (threat === "CRITICAL") {
          color = "#f43f5e"; // Rose-500
          glow = "rgba(244, 63, 94, 0.4)";
        } else if (threat === "HIGH") {
          color = "#f59e0b"; // Amber-500
          glow = "rgba(245, 158, 11, 0.4)";
        } else if (threat === "ELEVATED") {
          color = "#eab308"; // Yellow-500
          glow = "rgba(234, 179, 8, 0.3)";
        }

        const isSelected = selectedCountryCode === c.code;
        const isHovered = hoveredCode === c.code;

        // Calculate bubble ripple radius proportional to active case counts
        const baseRadius = Math.max(10, Math.min(45, Math.sqrt(cases) / 6));

        // Draw concentric expanding pulses for threat levels
        if (threat === "CRITICAL" || threat === "HIGH") {
          const pulseRadius = baseRadius + ((pulseTime * 25) % 35);
          const pulseOpacity = 1 - ((pulseRadius - baseRadius) / 35);

          ctx.strokeStyle = color;
          ctx.globalAlpha = Math.max(0, pulseOpacity);
          ctx.beginPath();
          ctx.arc(c.x, c.y, pulseRadius, 0, 2 * Math.PI);
          ctx.stroke();
          ctx.globalAlpha = 1.0; // reset
        }

        // Draw selection highlight rings
        if (isSelected) {
          ctx.strokeStyle = "#22d3ee";
          ctx.lineWidth = 1.5;
          ctx.beginPath();
          ctx.arc(c.x, c.y, baseRadius + 8, 0, 2 * Math.PI);
          ctx.stroke();

          // Reticle markings
          ctx.beginPath();
          ctx.moveTo(c.x - baseRadius - 12, c.y);
          ctx.lineTo(c.x - baseRadius - 4, c.y);
          ctx.moveTo(c.x + baseRadius + 4, c.y);
          ctx.lineTo(c.x + baseRadius + 12, c.y);
          ctx.moveTo(c.x, c.y - baseRadius - 12);
          ctx.lineTo(c.x, c.y - baseRadius - 4);
          ctx.moveTo(c.x, c.y + baseRadius + 4);
          ctx.lineTo(c.x, c.y + baseRadius + 12);
          ctx.stroke();
        }

        // Draw core country epicenter bubble
        ctx.fillStyle = isHovered ? "#ffffff" : color;
        ctx.beginPath();
        ctx.arc(c.x, c.y, isSelected || isHovered ? 6 : 4, 0, 2 * Math.PI);
        ctx.fill();

        // Draw glowing risk boundary shade
        ctx.fillStyle = glow;
        ctx.beginPath();
        ctx.arc(c.x, c.y, baseRadius, 0, 2 * Math.PI);
        ctx.fill();

        // Draw country ISO and stats labels
        ctx.fillStyle = isSelected ? "#22d3ee" : "#d4d4d8";
        ctx.font = "bold 9px 'Share Tech Mono', monospace";
        ctx.fillText(c.code, c.x + baseRadius + 4, c.y - 4);

        ctx.fillStyle = "#71717a";
        ctx.font = "8px 'Share Tech Mono', monospace";
        ctx.fillText(`${cases.toLocaleString()} ACT`, c.x + baseRadius + 4, c.y + 6);
      });

      animationId = requestAnimationFrame(render);
    };

    render();

    return () => {
      cancelAnimationFrame(animationId);
    };
  }, [selectedCountryCode, countryThreatLevels, countryActiveCases, hoveredCode]);

  // Handles click events on the canvas vector map
  const handleCanvasClick = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    const clickX = e.clientX - rect.left;
    const clickY = e.clientY - rect.top;

    const width = canvas.width;
    const height = canvas.height;

    // Detect if click is near any mapped country epicenter
    for (const c of COUNTRY_COORDINATES) {
      const coords = getScreenCoordinates(c.lat, c.lng, width, height);
      const distance = Math.sqrt((clickX - coords.x) ** 2 + (clickY - coords.y) ** 2);
      
      const cases = countryActiveCases[c.code] || 0;
      const baseRadius = Math.max(15, Math.min(45, Math.sqrt(cases) / 6));

      if (distance < baseRadius + 10) {
        onCountrySelect(c.code);
        break;
      }
    }
  };

  // Handles hover detection over epicenters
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
      const baseRadius = Math.max(15, Math.min(45, Math.sqrt(cases) / 6));

      if (distance < baseRadius + 10) {
        hovered = c.code;
        break;
      }
    }
    setHoveredCode(hovered);
  };

  return (
    <div className="absolute inset-0 z-0 bg-[#09090b]">
      {/* Dynamic vector digital coordinate background grid */}
      <div className="absolute inset-0 bg-cyber-grid bg-[size:40px_40px] opacity-10 pointer-events-none" />
      
      <canvas
        ref={canvasRef}
        onClick={handleCanvasClick}
        onMouseMove={handleCanvasMouseMove}
        className="w-full h-full block cursor-crosshair"
      />
    </div>
  );
}
