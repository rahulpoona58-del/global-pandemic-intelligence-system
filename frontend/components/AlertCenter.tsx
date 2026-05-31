"use client";

import React, { useState } from "react";
import { AlertCircle, ShieldAlert, Zap, Box, CheckCircle2, Search } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";

export interface SystemAlert {
  id: string;
  countryCode: string | null;
  countryName: string | null;
  type: "HOTSPOT" | "MUTATION" | "SHORTAGE" | "CAPACITY";
  severity: "INFO" | "WARNING" | "CRITICAL";
  title: string;
  message: string;
  timestamp: string;
  isResolved: boolean;
}

interface AlertCenterProps {
  alerts: SystemAlert[];
  onAlertClick: (countryCode: string) => void;
}

export default function AlertCenter({ alerts, onAlertClick }: AlertCenterProps) {
  const [activeFilter, setActiveFilter] = useState<string>("ALL");

  const filteredAlerts = alerts.filter(al => {
    if (activeFilter === "ALL") return true;
    return al.type === activeFilter;
  });

  const getAlertIcon = (type: string, severity: string) => {
    const size = "w-4 h-4";
    if (severity === "CRITICAL") {
      return <ShieldAlert className={`${size} text-emergency-red animate-alert-flash`} />;
    }
    
    switch (type) {
      case "HOTSPOT":
        return <Zap className={`${size} text-emergency-amber`} />;
      case "MUTATION":
        return <AlertCircle className={`${size} text-cyber-400`} />;
      case "SHORTAGE":
        return <Box className={`${size} text-emergency-yellow`} />;
      default:
        return <CheckCircle2 className={`${size} text-emergency-green`} />;
    }
  };

  const getSeverityStyles = (severity: string) => {
    switch (severity) {
      case "CRITICAL":
        return "border-l-2 border-l-emergency-red bg-emergency-red/5 hover:bg-emergency-red/10 border-zinc-800";
      case "WARNING":
        return "border-l-2 border-l-emergency-amber bg-emergency-amber/5 hover:bg-emergency-amber/10 border-zinc-800";
      default:
        return "border-l-2 border-l-cyber-400 bg-zinc-950/20 hover:bg-zinc-950/40 border-zinc-800";
    }
  };

  return (
    <div className="absolute top-24 left-4 bottom-24 w-80 z-40 flex flex-col gap-3 pointer-events-auto">
      
      {/* 1. Header Information Panel */}
      <div className="glass-panel p-4 rounded-lg flex flex-col gap-2.5 shadow-xl">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-1.5">
            <div className="w-1.5 h-1.5 bg-emergency-red rounded-full animate-alert-flash" />
            <h2 className="tech-mono text-xs tracking-widest font-bold text-zinc-300">
              OPERATIONAL_OUTBREAK_FEED
            </h2>
          </div>
          <span className="text-[10px] font-mono text-zinc-400 font-bold bg-zinc-900 border border-zinc-800 px-1.5 py-0.5 rounded shrink-0">
            {filteredAlerts.length} FLT
          </span>
        </div>

        {/* Category Filters */}
        <div className="grid grid-cols-5 gap-1 text-[9px] font-mono font-bold tracking-wider">
          {["ALL", "HOTSPOT", "MUTATION", "CAPACITY", "SHORTAGE"].map(filter => (
            <button
              key={filter}
              onClick={() => setActiveFilter(filter)}
              className={`py-1 rounded text-center truncate border transition-all ${
                activeFilter === filter
                  ? "bg-cyber-500/10 border-cyber-500/40 text-cyber-400 font-bold"
                  : "bg-zinc-950/40 border-zinc-800/80 text-zinc-500 hover:text-zinc-300 hover:border-zinc-700"
              }`}
              title={`Filter alerts by ${filter}`}
            >
              {filter === "CAPACITY" ? "ICU" : (filter === "SHORTAGE" ? "GEAR" : filter)}
            </button>
          ))}
        </div>
      </div>

      {/* 2. Chronological Alerts List Container */}
      <div className="flex-1 glass-panel rounded-lg shadow-xl overflow-hidden flex flex-col border-t border-zinc-800/80">
        
        {/* Alerts list area */}
        <div className="flex-1 overflow-y-auto p-3 flex flex-col gap-2">
          <AnimatePresence initial={false}>
            {filteredAlerts.length > 0 ? (
              filteredAlerts.map(alert => (
                <motion.div
                  key={alert.id}
                  layout
                  initial={{ opacity: 0, y: 15 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, scale: 0.95 }}
                  transition={{ duration: 0.2 }}
                  onClick={() => alert.countryCode && onAlertClick(alert.countryCode)}
                  className={`p-3 rounded-lg border glass-panel-hover cursor-pointer transition-all flex flex-col gap-1.5 ${getSeverityStyles(
                    alert.severity
                  )}`}
                >
                  {/* Alert Meta Header */}
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-1.5">
                      {getAlertIcon(alert.type, alert.severity)}
                      <span className="text-[10px] font-bold font-mono tracking-widest text-zinc-400">
                        {alert.type}
                      </span>
                    </div>
                    {alert.countryName && (
                      <span className="text-[9px] font-mono font-bold text-cyber-400 glow-cyan bg-cyber-950/20 border border-cyber-500/20 px-1 py-0.5 rounded uppercase">
                        {alert.countryName}
                      </span>
                    )}
                  </div>

                  {/* Title and message */}
                  <div className="flex flex-col gap-0.5">
                    <h3 className="text-xs font-bold text-zinc-100 tracking-wide leading-tight">
                      {alert.title}
                    </h3>
                    <p className="text-[10px] text-zinc-400 leading-normal">
                      {alert.message}
                    </p>
                  </div>

                  {/* Timestamp */}
                  <div className="flex items-center justify-between text-[8px] font-mono text-zinc-500 tracking-widest border-t border-zinc-800/60 pt-1.5 mt-0.5">
                    <span>SECTOR: {alert.countryCode || "GLOBAL"}</span>
                    <span>
                      {new Date(alert.timestamp).toLocaleTimeString([], {
                        hour: "2-digit",
                        minute: "2-digit",
                        second: "2-digit",
                        hour12: false
                      })}{" "}
                      UTC
                    </span>
                  </div>
                </motion.div>
              ))
            ) : (
              <div className="flex-1 flex flex-col items-center justify-center text-center p-6 gap-2">
                <CheckCircle2 className="w-8 h-8 text-zinc-600 animate-pulse" />
                <span className="text-[10px] font-mono text-zinc-500 tracking-widest uppercase">
                  NO_ALERTS_LOGGED_IN_SECTOR
                </span>
              </div>
            )}
          </AnimatePresence>
        </div>

        {/* Footer scan sweep readouts */}
        <div className="h-6 shrink-0 border-t border-zinc-800/80 bg-zinc-950/40 px-3 flex items-center justify-between text-[8px] font-mono text-zinc-500 tracking-widest">
          <span>OPERATIONAL_SYSTEMS: ACTIVE</span>
          <span className="animate-pulse">SCANNING...</span>
        </div>
      </div>
    </div>
  );
}
