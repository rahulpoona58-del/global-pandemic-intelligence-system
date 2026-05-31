"use client";

import React from "react";
import { Activity, ShieldAlert, Heart, X, Info, AlertTriangle } from "lucide-react";
import { motion } from "framer-motion";

interface HealthcareCapacityProps {
  countryCode: string;
  countryName: string;
  totalIcuBeds: number;
  occupiedIcuBeds: number;
  ventilatorUtilizationRate: number;
  ppeSupplyDays: number | null;
  healthcareWorkersInfected: number;
  hospitalStressIndex: number;
  onClose: () => void;
}

export default function HealthcareCapacity({
  countryCode,
  countryName,
  totalIcuBeds,
  occupiedIcuBeds,
  ventilatorUtilizationRate,
  ppeSupplyDays,
  healthcareWorkersInfected,
  hospitalStressIndex,
  onClose
}: HealthcareCapacityProps) {
  
  // Calculate occupancy metrics
  const occupancyRate = totalIcuBeds > 0 ? (occupiedIcuBeds / totalIcuBeds) * 100 : 0;
  
  // Renders a 10x10 grid representing 100 ICU beds (occupied vs available)
  const renderBedMatrix = () => {
    const beds = [];
    const occupiedCount = Math.round(occupancyRate); // How many beds out of 100 are occupied

    for (let i = 0; i < 100; i++) {
      const isOccupied = i < occupiedCount;
      const isVentilated = isOccupied && i < Math.round(occupiedCount * ventilatorUtilizationRate);

      let bedColor = "bg-emergency-green/30 border-emergency-green/60 shadow-[0_0_3px_#10b981]";
      if (isVentilated) {
        bedColor = "bg-emergency-red border-emergency-red shadow-[0_0_8px_#f43f5e] animate-pulse";
      } else if (isOccupied) {
        bedColor = "bg-emergency-amber border-emergency-amber shadow-[0_0_5px_#f59e0b]";
      }

      beds.push(
        <div 
          key={i} 
          className={`w-2.5 h-2.5 rounded-[1px] border ${bedColor} transition-all duration-300`} 
          title={isVentilated ? "ICU Bed Occupied (Ventilator Active)" : (isOccupied ? "ICU Bed Occupied" : "ICU Bed Available")}
        />
      );
    }
    return beds;
  };

  // Determine stress indicator styling
  let stressLevel = "LOW";
  let stressColor = "text-emergency-green border-emergency-green/30 bg-emergency-green/5";
  if (hospitalStressIndex > 70) {
    stressLevel = "CRITICAL LIMIT";
    stressColor = "text-emergency-red border-emergency-red/40 bg-emergency-red/10 animate-alert-flash";
  } else if (hospitalStressIndex > 40) {
    stressLevel = "HIGH STRESS";
    stressColor = "text-emergency-amber border-emergency-amber/30 bg-emergency-amber/5";
  } else if (hospitalStressIndex > 20) {
    stressLevel = "ELEVATED LEVEL";
    stressColor = "text-emergency-yellow border-emergency-yellow/30 bg-emergency-yellow/5";
  }

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.95, x: -20 }}
      animate={{ opacity: 1, scale: 1, x: 0 }}
      exit={{ opacity: 0, scale: 0.95, x: -20 }}
      transition={{ duration: 0.3 }}
      className="absolute top-24 left-[21.5rem] bottom-24 w-80 z-40 flex flex-col gap-3 pointer-events-auto"
    >
      {/* 1. Header with Close Button */}
      <div className="glass-panel p-4 rounded-lg flex flex-col gap-2 shadow-xl">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-1.5">
            <Heart className="w-4 h-4 text-emergency-red animate-pulse" />
            <h2 className="tech-mono text-xs tracking-widest font-bold text-zinc-300">
              HEALTHCARE_CAPACITY
            </h2>
          </div>
          <button
            onClick={onClose}
            className="w-5 h-5 rounded flex items-center justify-center bg-zinc-900 border border-zinc-800 text-zinc-500 hover:text-zinc-300 hover:bg-zinc-800 transition-all"
            title="Close Healthcare Monitor"
          >
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
        <p className="text-[10px] text-zinc-400 leading-normal">
          Real-time Intensive Care Unit occupancy, clinical ventilator tracking, and hospital stress coefficients.
        </p>
      </div>

      {/* 2. Tactical Telemetry HUD Panel */}
      <div className="flex-1 glass-panel rounded-lg shadow-xl overflow-hidden flex flex-col p-4 gap-3.5 border-t border-zinc-800/80">
        
        {/* ICU Bed status matrix grid */}
        <div className="flex flex-col gap-2">
          <div className="flex justify-between items-center text-[9px] font-mono font-bold text-zinc-400 uppercase tracking-wider">
            <span>ICU_BED_STATUS_GRID (100_UNITS)</span>
            <span className="text-zinc-200">{occupancyRate.toFixed(0)}% OCC</span>
          </div>

          <div className="bg-zinc-950/40 rounded border border-zinc-900 p-3 flex flex-col gap-3 items-center">
            {/* Grid 10x10 layout */}
            <div className="grid grid-cols-10 gap-1.5">
              {renderBedMatrix()}
            </div>
            
            {/* Grid legend metrics */}
            <div className="flex gap-4 text-[8px] font-mono tracking-wider font-bold">
              <span className="flex items-center gap-1 text-emergency-green">
                <span className="w-1.5 h-1.5 bg-emergency-green rounded-full shadow-[0_0_4px_#10b981]" />
                UNOCCUPIED ({100 - Math.round(occupancyRate)})
              </span>
              <span className="flex items-center gap-1 text-emergency-amber">
                <span className="w-1.5 h-1.5 bg-emergency-amber rounded-full shadow-[0_0_4px_#f59e0b]" />
                OCCUPIED ({Math.round(occupancyRate) - Math.round(occupancyRate * ventilatorUtilizationRate)})
              </span>
              <span className="flex items-center gap-1 text-emergency-red">
                <span className="w-1.5 h-1.5 bg-emergency-red rounded-full shadow-[0_0_4px_#f43f5e] animate-pulse" />
                VENTILATOR ({Math.round(occupancyRate * ventilatorUtilizationRate)})
              </span>
            </div>
          </div>
        </div>

        {/* Circular Ventilator Demand Dial */}
        <div className="grid grid-cols-2 gap-3 items-center border-t border-zinc-900 pt-3.5 shrink-0">
          <div className="flex flex-col gap-1 font-mono text-[9px]">
            <span className="text-zinc-500 uppercase tracking-widest text-[8px]">
              VENTILATOR_DEMAND_DIAL
            </span>
            <span className="text-zinc-200 font-bold">
              {occupiedIcuBeds.toLocaleString()} / {totalIcuBeds.toLocaleString()} BEDS
            </span>
            <span className="text-emergency-amber font-bold flex items-center gap-1">
              <span className="w-1.5 h-1.5 bg-emergency-amber rounded-full glow-amber" />
              {(ventilatorUtilizationRate * 100).toFixed(0)}% LOAD
            </span>
          </div>
          
          <div className="flex justify-center">
            {/* SVG circle dial */}
            <svg className="w-16 h-16 transform -rotate-90">
              <circle cx="32" cy="32" r="28" fill="none" stroke="rgba(39, 39, 42, 0.3)" strokeWidth="4" />
              <circle 
                cx="32" cy="32" r="28" fill="none" 
                stroke="#f59e0b" strokeWidth="4.5"
                strokeDasharray={`${2 * Math.PI * 28}`}
                strokeDashoffset={`${2 * Math.PI * 28 * (1 - ventilatorUtilizationRate)}`}
                strokeLinecap="round"
                className="transition-all duration-500"
                style={{ filter: "drop-shadow(0 0 4px rgba(245, 158, 11, 0.4))" }}
              />
            </svg>
          </div>
        </div>

        {/* Hospital Stress index speedometer */}
        <div className="flex flex-col gap-2 border-t border-zinc-900 pt-3.5 shrink-0">
          <div className="flex justify-between items-center text-[9px] font-mono font-bold text-zinc-400 tracking-wider">
            <span>HOSPITAL_STRESS_INDEX_GAUGE</span>
            <span className="text-zinc-100">{hospitalStressIndex.toFixed(1)} / 100</span>
          </div>

          <div className="w-full flex flex-col gap-1 font-mono text-[9px]">
            {/* Linear Gauge */}
            <div className="w-full h-2 bg-zinc-900 border border-zinc-800 rounded-sm overflow-hidden p-[1px]">
              <div 
                className={`h-full rounded-sm transition-all duration-300 ${
                  hospitalStressIndex > 70 ? "bg-emergency-red shadow-[0_0_8px_#f43f5e]" : (hospitalStressIndex > 40 ? "bg-emergency-amber" : "bg-cyber-400")
                }`}
                style={{ width: `${hospitalStressIndex}%` }}
              />
            </div>
            {/* Status alerts */}
            <div className={`border px-2 py-0.5 rounded text-[8px] font-bold tracking-widest text-center mt-1 uppercase ${stressColor}`}>
              {stressLevel}
            </div>
          </div>
        </div>

        {/* Operational Staff Status & PPE Reserves */}
        <div className="flex flex-col gap-2.5 border-t border-zinc-900 pt-3.5 shrink-0 mt-auto">
          {/* Healthcare Workers Infected warnings */}
          <div className="flex items-center justify-between font-mono text-[9px]">
            <span className="text-zinc-500 flex items-center gap-1.5">
              <AlertTriangle className="w-3.5 h-3.5 text-emergency-yellow shrink-0" />
              INFECTED_MEDICAL_STAFF
            </span>
            <span className="text-zinc-200 font-bold">
              {healthcareWorkersInfected.toLocaleString()} STAFF
            </span>
          </div>

          {/* PPE Inventory */}
          <div className="flex items-center justify-between font-mono text-[9px]">
            <span className="text-zinc-500 flex items-center gap-1.5">
              <Info className="w-3.5 h-3.5 text-cyber-500 shrink-0" />
              PPE_GEAR_RESERVES
            </span>
            <span className={`font-bold ${ppeSupplyDays && ppeSupplyDays < 15 ? "text-emergency-red animate-alert-flash glow-rose" : "text-cyber-400 glow-cyan"}`}>
              {ppeSupplyDays ? `${ppeSupplyDays} DAYS LEFT` : "CRITICAL SHIELD DOWN"}
            </span>
          </div>
        </div>

        {/* Footer */}
        <div className="h-4 shrink-0 flex items-center justify-between text-[7px] font-mono text-zinc-600 tracking-widest uppercase">
          <span>BED_MONITORING: ON</span>
          <span>PPE_STATUS: {ppeSupplyDays && ppeSupplyDays > 30 ? "SECURE" : "WARNING"}</span>
        </div>
      </div>
    </motion.div>
  );
}
