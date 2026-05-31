"use client";

import React, { useRef, useEffect, useState } from "react";
import { Compass, ShieldAlert, Activity, Radio, Target } from "lucide-react";

interface Hotspot {
  code: string;
  name: string;
  x: number;  // SVG percentage
  y: number;  // SVG percentage
  lat: number;
  lng: number;
}

const SEED_HOTSPOTS: Hotspot[] = [
  { code: "USA", name: "United States", x: 20, y: 35, lat: 37.0902, lng: -95.7129 },
  { code: "BRA", name: "Brazil", x: 32, y: 68, lat: -14.2350, lng: -51.9253 },
  { code: "GBR", name: "United Kingdom", x: 46, y: 26, lat: 55.3781, lng: -3.4360 },
  { code: "DEU", name: "Germany", x: 50, y: 28, lat: 51.1657, lng: 10.4515 },
  { code: "CHN", name: "China", x: 72, y: 38, lat: 35.8617, lng: 104.1954 },
  { code: "IND", name: "India", x: 68, y: 44, lat: 20.5937, lng: 78.9629 },
  { code: "JPN", name: "Japan", x: 84, y: 36, lat: 36.2048, lng: 138.2529 },
  { code: "AUS", name: "Australia", x: 86, y: 78, lat: -25.2744, lng: 133.7751 },
];

// Infection vectors representing Deck.gl ArcLayer flows
interface OutbreakArc {
  source: string;
  target: string;
  color: string;
  height: number; // Curvature height
}

const INFECTION_ARCS: OutbreakArc[] = [
  { source: "CHN", target: "GBR", color: "#f43f5e", height: -12 },
  { source: "IND", target: "JPN", color: "#f59e0b", height: -8 },
  { source: "BRA", target: "USA", color: "#f43f5e", height: -10 },
  { source: "IND", target: "AUS", color: "#eab308", height: 10 },
  { source: "DEU", target: "GBR", color: "#10b981", height: -4 },
  { source: "USA", target: "JPN", color: "#22d3ee", height: -14 }
];

interface AnimatedOutbreakMapProps {
  selectedCountryCode: string;
  onCountrySelect: (code: string, name: string) => void;
  countryThreatLevels: Record<string, string>;
  countryActiveCases: Record<string, number>;
}

export default function AnimatedOutbreakMap({
  selectedCountryCode,
  onCountrySelect,
  countryThreatLevels,
  countryActiveCases
}: AnimatedOutbreakMapProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [animationTick, setAnimationTick] = useState<number>(0);
  const [crosshairPos, setCrosshairPos] = useState({ x: 20, y: 35 });

  // Update target crosshair pos if selected country code switches
  useEffect(() => {
    const active = SEED_HOTSPOTS.find(h => h.code === selectedCountryCode);
    if (active) {
      setCrosshairPos({ x: active.x, y: active.y });
    }
  }, [selectedCountryCode]);

  useEffect(() => {
    let animFrame: number;
    let tick = 0;

    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const resizeCanvas = () => {
      canvas.width = canvas.parentElement?.clientWidth || window.innerWidth;
      canvas.height = canvas.parentElement?.clientHeight || window.innerHeight;
    };

    resizeCanvas();
    window.addEventListener("resize", resizeCanvas);

    const getThreatRGB = (code: string, alpha: number = 1.0) => {
      const level = countryThreatLevels[code] || "LOW";
      switch (level) {
        case "CRITICAL": return `rgba(244, 63, 94, ${alpha})`; // Rose
        case "HIGH": return `rgba(245, 158, 11, ${alpha})`;    // Amber
        case "ELEVATED": return `rgba(234, 179, 8, ${alpha})`; // Yellow
        default: return `rgba(16, 185, 129, ${alpha})`;       // Emerald
      }
    };

    const drawFrame = () => {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      tick += 0.015;

      const w = canvas.width;
      const h = canvas.height;

      // 1. Draw cyber grid backgrounds
      ctx.strokeStyle = "rgba(63, 63, 70, 0.15)";
      ctx.lineWidth = 0.5;
      const gridSize = 40;
      for (let x = 0; x < w; x += gridSize) {
        ctx.beginPath();
        ctx.moveTo(x, 0);
        ctx.lineTo(x, h);
        ctx.stroke();
      }
      for (let y = 0; y < h; y += gridSize) {
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(w, y);
        ctx.stroke();
      }

      // 2. Draw geographical continent reference boundaries (Abstract glowing vector circles)
      ctx.strokeStyle = "rgba(63, 63, 70, 0.25)";
      ctx.setLineDash([2, 4]);
      
      const drawContinentCircle = (cx: number, cy: number, r: number) => {
        ctx.beginPath();
        ctx.arc(cx, cy, r, 0, Math.PI * 2);
        ctx.stroke();
      };
      
      drawContinentCircle(w * 0.20, h * 0.35, Math.min(w, h) * 0.15); // NA
      drawContinentCircle(w * 0.32, h * 0.68, Math.min(w, h) * 0.13); // SA
      drawContinentCircle(w * 0.48, h * 0.28, Math.min(w, h) * 0.10); // EU
      drawContinentCircle(w * 0.54, h * 0.70, Math.min(w, h) * 0.12); // AF
      drawContinentCircle(w * 0.72, h * 0.38, Math.min(w, h) * 0.16); // AS
      drawContinentCircle(w * 0.86, h * 0.78, Math.min(w, h) * 0.11); // AU

      ctx.setLineDash([]); // Reset

      // 3. Draw Deck.gl ArcLayer flows (Infection spread animations)
      INFECTION_ARCS.forEach(arc => {
        const srcNode = SEED_HOTSPOTS.find(ho => ho.code === arc.source);
        const dstNode = SEED_HOTSPOTS.find(ho => ho.code === arc.target);
        
        if (srcNode && dstNode) {
          const sx = (srcNode.x / 100) * w;
          const sy = (srcNode.y / 100) * h;
          const dx = (dstNode.x / 100) * w;
          const dy = (dstNode.y / 100) * h;

          // Draw Bezier curved arc
          const mx = (sx + dx) / 2;
          const my = (sy + dy) / 2 + (arc.height * (h / 100)); // offset height

          ctx.beginPath();
          ctx.moveTo(sx, sy);
          ctx.quadraticCurveTo(mx, my, dx, dy);
          
          // Outer glow for arcs
          ctx.strokeStyle = getThreatRGB(arc.source, 0.15);
          ctx.lineWidth = 2.5;
          ctx.stroke();
          
          // Core thin trajectory line
          ctx.strokeStyle = getThreatRGB(arc.source, 0.4);
          ctx.lineWidth = 0.8;
          ctx.stroke();

          // Animate a glowing packet of light along the bezier curve
          const progress = (tick * 0.35 + INFECTION_ARCS.indexOf(arc) * 0.18) % 1.0;
          
          // Calculate quadratic bezier point at progress (t)
          const px = (1 - progress) * (1 - progress) * sx + 2 * (1 - progress) * progress * mx + progress * progress * dx;
          const py = (1 - progress) * (1 - progress) * sy + 2 * (1 - progress) * progress * my + progress * progress * dy;

          // Drawing glowing particles
          const grad = ctx.createRadialGradient(px, py, 0, px, py, 6);
          grad.addColorStop(0, "#ffffff");
          grad.addColorStop(0.3, getThreatRGB(arc.source, 0.9));
          grad.addColorStop(1, "transparent");
          
          ctx.fillStyle = grad;
          ctx.beginPath();
          ctx.arc(px, py, 6, 0, Math.PI * 2);
          ctx.fill();
        }
      });

      // 4. Draw Concentric Pulsing Outbreak Hotspots (Deck.gl Icon/Scatterplot emulation)
      SEED_HOTSPOTS.forEach(country => {
        const cx = (country.x / 100) * w;
        const cy = (country.y / 100) * h;
        const cases = countryActiveCases[country.code] || 0;
        
        const threatColor = getThreatRGB(country.code, 1.0);
        const threatFill = getThreatRGB(country.code, 0.15);
        const isActive = selectedCountryCode === country.code;

        // Pulse scale relates directly to active caseload
        const scale = Math.min(1.5, 0.6 + (cases / 180000));
        const pulse = (tick * 40) % 100; // concentric expanding radius indicator (0 to 100)
        
        ctx.strokeStyle = getThreatRGB(country.code, 1.0 - (pulse / 100));
        ctx.lineWidth = 0.75;
        ctx.beginPath();
        ctx.arc(cx, cy, (pulse * 0.35) * scale, 0, Math.PI * 2);
        ctx.stroke();

        // Core dot
        const grad = ctx.createRadialGradient(cx, cy, 0, cx, cy, isActive ? 8 : 4);
        grad.addColorStop(0, "#ffffff");
        grad.addColorStop(0.5, threatColor);
        grad.addColorStop(1, "transparent");
        
        ctx.fillStyle = grad;
        ctx.beginPath();
        ctx.arc(cx, cy, isActive ? 8 : 4, 0, Math.PI * 2);
        ctx.fill();

        // Draw country label telemetry overlays
        ctx.fillStyle = "rgba(9, 9, 11, 0.85)";
        ctx.strokeStyle = "rgba(63, 63, 70, 0.6)";
        ctx.lineWidth = 0.5;
        
        const labelText = `${country.code} // ${cases.toLocaleString()} CAS`;
        ctx.font = "bold 9px monospace";
        const textWidth = ctx.measureText(labelText).width;
        
        const boxX = cx + 8;
        const boxY = cy - 14;
        
        ctx.beginPath();
        ctx.rect(boxX, boxY, textWidth + 12, 14);
        ctx.fill();
        ctx.stroke();

        ctx.fillStyle = threatColor;
        ctx.fillText(labelText, boxX + 6, boxY + 10);
      });

      // 5. Draw Target Reticle details
      const targetX = (crosshairPos.x / 100) * w;
      const targetY = (crosshairPos.y / 100) * h;

      ctx.strokeStyle = "rgba(6, 182, 212, 0.8)";
      ctx.lineWidth = 1;
      
      // Target Ring
      ctx.beginPath();
      ctx.arc(targetX, targetY, 20, 0, Math.PI * 2);
      ctx.stroke();
      
      // Crosshair dashes
      ctx.beginPath();
      ctx.moveTo(targetX - 28, targetY); ctx.lineTo(targetX - 12, targetY);
      ctx.moveTo(targetX + 12, targetY); ctx.lineTo(targetX + 28, targetY);
      ctx.moveTo(targetX, targetY - 28); ctx.lineTo(targetX, targetY - 12);
      ctx.moveTo(targetX, targetY + 12); ctx.lineTo(targetX, targetY + 28);
      ctx.stroke();

      animFrame = requestAnimationFrame(drawFrame);
    };

    drawFrame();

    return () => {
      cancelAnimationFrame(animFrame);
      window.removeEventListener("resize", resizeCanvas);
    };
  }, [countryThreatLevels, countryActiveCases, crosshairPos, selectedCountryCode]);

  const handleCanvasClick = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const rect = canvas.getBoundingClientRect();
    const clickX = ((e.clientX - rect.left) / canvas.width) * 100;
    const clickY = ((e.clientY - rect.top) / canvas.height) * 100;

    // Find nearest country within a 6% boundary threshold radius
    let nearest: any = null;
    let minDistance = 999.0;

    SEED_HOTSPOTS.forEach(ho => {
      const distance = Math.sqrt((ho.x - clickX) ** 2 + (ho.y - clickY) ** 2);
      if (distance < minDistance) {
        minDistance = distance;
        nearest = ho;
      }
    });

    if (nearest && minDistance < 6.0) {
      onCountrySelect(nearest.code, nearest.name);
    }
  };

  return (
    <div className="absolute inset-0 z-10 w-full h-full bg-[#09090b] overflow-hidden">
      {/* 1. Canvas Layer rendering 60 FPS animations */}
      <canvas
        ref={canvasRef}
        onClick={handleCanvasClick}
        className="w-full h-full cursor-crosshair block"
      />

      {/* 2. Top-left radar sweep operations banner status indicator */}
      <div className="absolute bottom-20 left-4 z-40 glass-panel px-4 py-2.5 rounded-lg flex items-center gap-4 border-zinc-800/80 text-[10px] font-mono text-zinc-400 shadow-xl pointer-events-auto">
        <Compass className="w-4 h-4 text-cyber-500 animate-spin" style={{ animationDuration: "20s" }} />
        
        <div className="flex gap-4">
          <div className="flex flex-col">
            <span className="text-[8px] text-zinc-500 uppercase tracking-widest">EOC_TARGET_LAT</span>
            <span className="font-bold text-zinc-200">
              {SEED_HOTSPOTS.find(c => c.code === selectedCountryCode)?.lat.toFixed(4) || "00.0000"}° N
            </span>
          </div>
          <div className="flex flex-col">
            <span className="text-[8px] text-zinc-500 uppercase tracking-widest">EOC_TARGET_LNG</span>
            <span className="font-bold text-zinc-200">
              {SEED_HOTSPOTS.find(c => c.code === selectedCountryCode)?.lng.toFixed(4) || "00.0000"}° E
            </span>
          </div>
          <div className="flex flex-col">
            <span className="text-[8px] text-zinc-500 uppercase tracking-widest">MAP_PROJECTION</span>
            <span className="font-bold text-cyber-400 glow-cyan">DECK_GL_MERCATOR_3.5</span>
          </div>
        </div>
      </div>
    </div>
  );
}
