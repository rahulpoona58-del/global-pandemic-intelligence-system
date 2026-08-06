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
  
  const occupancyRate = totalIcuBeds > 0 ? (occupiedIcuBeds / totalIcuBeds) * 100 : 0;
  
  const renderBedMatrix = () => {
    const beds = [];
    const occupiedCount = Math.round(occupancyRate);

    for (let i = 0; i < 100; i++) {
      const isOccupied = i < occupiedCount;
      const isVentilated = isOccupied && i < Math.round(occupiedCount * ventilatorUtilizationRate);

      let bedColor = "bg-slate-100 border-slate-200";
      if (isVentilated) {
        bedColor = "bg-[#D32F2F] border-[#D32F2F]";
      } else if (isOccupied) {
        bedColor = "bg-[#ED6C02] border-[#ED6C02]";
      }

      beds.push(
        <div 
          key={i} 
          className={`w-2.5 h-2.5 rounded-[1px] border ${bedColor} transition-all duration-200`} 
          title={isVentilated ? "ICU Bed Occupied (Ventilator Active)" : (isOccupied ? "ICU Bed Occupied" : "ICU Bed Available")}
        />
      );
    }
    return beds;
  };

  let stressLevel = "STABLE";
  let stressColorClass = "text-[#2E7D32] border-[#2E7D32]/20 bg-green-50/50";
  if (hospitalStressIndex > 70) {
    stressLevel = "CRITICAL CONTAINMENT PHASE";
    stressColorClass = "text-[#D32F2F] border-[#D32F2F]/20 bg-red-50/50";
  } else if (hospitalStressIndex > 40) {
    stressLevel = "HIGH SECTOR LOAD";
    stressColorClass = "text-[#ED6C02] border-[#ED6C02]/20 bg-amber-50/50";
  } else if (hospitalStressIndex > 20) {
    stressLevel = "ELEVATED SECTOR LOAD";
    stressColorClass = "text-[#0F4C81] border-[#0F4C81]/20 bg-blue-50/50";
  }

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.96, x: -20 }}
      animate={{ opacity: 1, scale: 1, x: 0 }}
      exit={{ opacity: 0, scale: 0.96, x: -20 }}
      transition={{ duration: 0.2 }}
      className="absolute top-28 left-[21.5rem] bottom-6 w-80 z-40 flex flex-col gap-3 pointer-events-auto"
    >
      {/* 1. Header with Close Button */}
      <div className="bg-white border border-slate-200 p-4 rounded-lg flex flex-col gap-1.5 shadow-md shrink-0">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-1.5">
            <Heart className="w-4 h-4 text-[#D32F2F]" />
            <h2 className="font-bold text-xs text-[#0F4C81] tracking-wider uppercase font-mono">
              Healthcare Capacity
            </h2>
          </div>
          <button
            onClick={onClose}
            className="w-6 h-6 rounded bg-slate-50 border border-slate-200 text-slate-400 hover:text-slate-700 hover:bg-slate-100 transition-all flex items-center justify-center"
            title="Close Capacity Monitor Overlay"
          >
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
        <p className="text-[10px] text-slate-500 leading-normal font-medium">
          Real-time intensive care unit bed occupancy, clinical ventilator allocations, and localized stress factors.
        </p>
      </div>

      {/* 2. Tactical Telemetry HUD Panel */}
      <div className="flex-1 bg-white border border-slate-200 rounded-lg shadow-md overflow-hidden flex flex-col p-4 gap-3.5">
        
        {/* ICU Bed status matrix grid */}
        <div className="flex flex-col gap-2">
          <div className="flex justify-between items-center text-[9px] font-bold text-slate-400 uppercase tracking-wider">
            <span>ICU Bed Allocation (100 units)</span>
            <span className="text-slate-700 font-bold">{occupancyRate.toFixed(0)}% Occupied</span>
          </div>

          <div className="bg-slate-50 rounded-lg border border-slate-200 p-3 flex flex-col gap-3 items-center">
            <div className="grid grid-cols-10 gap-1.5">
              {renderBedMatrix()}
            </div>
            
            {/* Grid legend metrics */}
            <div className="flex gap-4 text-[8px] tracking-wider font-bold">
              <span className="flex items-center gap-1 text-slate-400">
                <span className="w-2 h-2 bg-slate-200 rounded-full" />
                Available ({100 - Math.round(occupancyRate)})
              </span>
              <span className="flex items-center gap-1 text-[#ED6C02]">
                <span className="w-2 h-2 bg-[#ED6C02] rounded-full" />
                Occupied ({Math.round(occupancyRate) - Math.round(occupancyRate * ventilatorUtilizationRate)})
              </span>
              <span className="flex items-center gap-1 text-[#D32F2F]">
                <span className="w-2 h-2 bg-[#D32F2F] rounded-full" />
                Ventilator ({Math.round(occupancyRate * ventilatorUtilizationRate)})
              </span>
            </div>
          </div>
        </div>

        {/* Circular Ventilator Demand Dial */}
        <div className="grid grid-cols-2 gap-3 items-center border-t border-slate-100 pt-3.5 shrink-0">
          <div className="flex flex-col gap-1 text-[9.5px]">
            <span className="text-slate-400 font-bold uppercase tracking-wider text-[8px]">
              Ventilator Load
            </span>
            <span className="text-slate-700 font-bold">
              {occupiedIcuBeds.toLocaleString()} / {totalIcuBeds.toLocaleString()} Beds
            </span>
            <span className="text-[#ED6C02] font-bold flex items-center gap-1">
              <span className="w-1.5 h-1.5 bg-[#ED6C02] rounded-full" />
              {(ventilatorUtilizationRate * 100).toFixed(0)}% Utilized
            </span>
          </div>
          
          <div className="flex justify-center">
            <svg className="w-14 h-14 transform -rotate-90">
              <circle cx="28" cy="28" r="24" fill="none" stroke="#F1F5F9" strokeWidth="4.5" />
              <circle 
                cx="28" cy="28" r="24" fill="none" 
                stroke="#ED6C02" strokeWidth="4.5"
                strokeDasharray={`${2 * Math.PI * 24}`}
                strokeDashoffset={`${2 * Math.PI * 24 * (1 - ventilatorUtilizationRate)}`}
                strokeLinecap="round"
                className="transition-all duration-300"
              />
            </svg>
          </div>
        </div>

        {/* Hospital Stress index progress */}
        <div className="flex flex-col gap-2 border-t border-slate-100 pt-3.5 shrink-0">
          <div className="flex justify-between items-center text-[9px] font-bold text-slate-400 tracking-wider">
            <span>Healthcare Stress Index</span>
            <span className="text-slate-700 font-bold">{hospitalStressIndex.toFixed(1)} / 100</span>
          </div>

          <div className="w-full flex flex-col gap-1 text-[9.5px]">
            <div className="w-full h-2.5 bg-slate-100 border border-slate-200/50 rounded-full overflow-hidden p-[1px]">
              <div 
                className={`h-full rounded-full transition-all duration-300 ${
                  hospitalStressIndex > 70 ? "bg-[#D32F2F]" : (hospitalStressIndex > 40 ? "bg-[#ED6C02]" : "bg-[#0F4C81]")
                }`}
                style={{ width: `${hospitalStressIndex}%` }}
              />
            </div>
            {/* Status alerts */}
            <div className={`border px-2 py-0.5 rounded text-[8px] font-bold tracking-widest text-center mt-1 uppercase ${stressColorClass}`}>
              {stressLevel}
            </div>
          </div>
        </div>

        {/* Operational Staff Status & PPE Reserves */}
        <div className="flex flex-col gap-2.5 border-t border-slate-100 pt-3.5 shrink-0 mt-auto">
          {/* Healthcare Workers Infected warnings */}
          <div className="flex items-center justify-between text-[9.5px]">
            <span className="text-slate-500 flex items-center gap-1.5 font-medium">
              <AlertTriangle className="w-3.5 h-3.5 text-[#ED6C02] shrink-0" />
              Infected Medical Staff
            </span>
            <span className="text-slate-700 font-bold">
              {healthcareWorkersInfected.toLocaleString()} Staff
            </span>
          </div>

          {/* PPE Inventory */}
          <div className="flex items-center justify-between text-[9.5px]">
            <span className="text-slate-500 flex items-center gap-1.5 font-medium">
              <Info className="w-3.5 h-3.5 text-[#0F4C81] shrink-0" />
              PPE Reserves Days
            </span>
            <span className={`font-bold ${ppeSupplyDays && ppeSupplyDays < 15 ? "text-[#D32F2F]" : "text-[#0F4C81]"}`}>
              {ppeSupplyDays ? `${ppeSupplyDays} Days Left` : "Critical Shield Down"}
            </span>
          </div>
        </div>

        {/* Footer */}
        <div className="h-4 shrink-0 flex items-center justify-between text-[8px] font-bold text-slate-400 tracking-wider uppercase border-t border-slate-100 pt-2">
          <span>Bed Registry: Online</span>
          <span>PPE Status: {ppeSupplyDays && ppeSupplyDays > 30 ? "Secure" : "Warning"}</span>
        </div>
      </div>
    </motion.div>
  );
}
