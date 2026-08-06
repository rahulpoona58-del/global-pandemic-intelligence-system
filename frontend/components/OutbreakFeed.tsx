"use client";

import React, { useState, useEffect } from "react";
import { AlertCircle, ShieldAlert, Zap, Box, CheckCircle2, Globe, Sparkles, Loader2, RefreshCw } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import { useQuery } from "@tanstack/react-query";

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

interface OutbreakFeedProps {
  alerts: SystemAlert[];
  onAlertClick: (countryCode: string) => void;
  token?: string;
}

export default function OutbreakFeed({ alerts, onAlertClick, token }: OutbreakFeedProps) {
  const [feedType, setFeedType] = useState<"ALERTS" | "VERIFICATION">("ALERTS");
  const [activeFilter, setActiveFilter] = useState<string>("ALL");
  const [verifyingId, setVerifyingId] = useState<string | null>(null);
  const [verifications, setVerifications] = useState<Record<string, any>>({});

  // 1. Fetch Ingested News Reports using React Query
  const { data: newsReports = [], isLoading: isLoadingNews, refetch: refetchNews } = useQuery({
    queryKey: ["news-reports-feed"],
    queryFn: async () => {
      if (!token) return [];
      const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 
        (typeof window !== "undefined" && window.location.hostname === "localhost" 
          ? "http://localhost:8000" 
          : "https://api-pandemic-intelligence.antigravity.app");

      const res = await fetch(`${API_BASE_URL}/api/news`, {
        headers: {
          "Authorization": `Bearer ${token}`,
          "Content-Type": "application/json"
        }
      });
      if (!res.ok) return [];
      return res.json();
    },
    enabled: !!token && feedType === "VERIFICATION"
  });

  // Pre-load active verifications history to prevent needing to re-trigger
  useQuery({
    queryKey: ["verification-history-feed"],
    queryFn: async () => {
      if (!token) return [];
      const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
      const res = await fetch(`${API_BASE_URL}/api/verification/history`, {
        headers: { "Authorization": `Bearer ${token}` }
      });
      if (res.ok) {
        const history = await res.json();
        const mapping: Record<string, any> = {};
        history.forEach((h: any) => {
          if (!mapping[h.news_report_id]) {
            mapping[h.news_report_id] = h;
          }
        });
        setVerifications(prev => ({ ...prev, ...mapping }));
      }
      return [];
    },
    enabled: !!token && feedType === "VERIFICATION"
  });

  const handleVerifyReport = async (e: React.MouseEvent, reportId: string) => {
    e.stopPropagation();
    if (verifyingId) return;
    setVerifyingId(reportId);

    try {
      const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
      const res = await fetch(`${API_BASE_URL}/api/verify`, {
        method: "POST",
        headers: {
          "Authorization": `Bearer ${token}`,
          "Content-Type": "application/json"
        },
        body: JSON.stringify({ news_report_id: reportId })
      });
      if (res.ok) {
        const result = await res.json();
        setVerifications(prev => ({ ...prev, [reportId]: result }));
      }
    } catch (err) {
      console.error("Verification failed:", err);
    } finally {
      setVerifyingId(null);
    }
  };

  const filteredAlerts = alerts.filter(al => {
    if (activeFilter === "ALL") return true;
    return al.type === activeFilter;
  });

  const getAlertIcon = (type: string, severity: string) => {
    const size = "w-3.5 h-3.5";
    if (severity === "CRITICAL") {
      return <ShieldAlert className={`${size} text-[#D32F2F]`} />;
    }
    switch (type) {
      case "HOTSPOT":
        return <Zap className={`${size} text-[#ED6C02]`} />;
      case "MUTATION":
        return <AlertCircle className={`${size} text-[#0F4C81]`} />;
      case "SHORTAGE":
        return <Box className={`${size} text-[#ED6C02]`} />;
      default:
        return <CheckCircle2 className={`${size} text-[#2E7D32]`} />;
    }
  };

  const getSeverityStyles = (severity: string) => {
    switch (severity) {
      case "CRITICAL":
        return "border-l-3 border-l-[#D32F2F] bg-red-50/40 hover:bg-red-50";
      case "WARNING":
        return "border-l-3 border-l-[#ED6C02] bg-amber-50/30 hover:bg-amber-50/50";
      default:
        return "border-l-3 border-l-slate-400 bg-slate-50/50 hover:bg-slate-100/80";
    }
  };

  const getVerificationBadgeStyles = (status: string) => {
    switch (status) {
      case "CONFIRMED":
        return "bg-[#2E7D32] text-white";
      case "LIKELY_TRUE":
        return "bg-[#0F4C81] text-white";
      case "UNVERIFIED":
        return "bg-slate-500 text-white";
      case "CONFLICTING_EVIDENCE":
        return "bg-[#ED6C02] text-white";
      case "LIKELY_FALSE":
        return "bg-[#D32F2F] text-white";
      default:
        return "bg-slate-400 text-white";
    }
  };

  return (
    <div className="absolute top-28 left-4 bottom-6 w-80 z-40 flex flex-col gap-3 pointer-events-auto">
      
      {/* Tab Switcher */}
      <div className="bg-white border border-slate-200 p-1.5 rounded-lg shadow-sm grid grid-cols-2 gap-1 text-[10px] font-bold">
        <button
          onClick={() => setFeedType("ALERTS")}
          className={`py-1.5 rounded-md text-center transition-all ${
            feedType === "ALERTS"
              ? "bg-[#0F4C81] text-white"
              : "text-slate-500 hover:bg-slate-50"
          }`}
        >
          Outbreak Alerts
        </button>
        <button
          onClick={() => setFeedType("VERIFICATION")}
          className={`py-1.5 rounded-md text-center transition-all ${
            feedType === "VERIFICATION"
              ? "bg-[#0F4C81] text-white"
              : "text-slate-500 hover:bg-slate-50"
          }`}
        >
          AI Disease Intel
        </button>
      </div>

      {feedType === "ALERTS" ? (
        <>
          {/* Category Filter Header */}
          <div className="bg-white border border-slate-200 p-3.5 rounded-lg flex flex-col gap-2 shadow-sm">
            <div className="flex items-center justify-between">
              <span className="font-bold text-[10px] text-[#0F4C81] tracking-wider uppercase font-mono">
                Surveillance Feed
              </span>
              <span className="text-[9px] font-bold text-slate-500 bg-slate-100 border border-slate-200 px-1.5 py-0.5 rounded">
                {filteredAlerts.length} Events
              </span>
            </div>

            {/* Categories grid */}
            <div className="grid grid-cols-5 gap-1 text-[8.5px] font-bold">
              {["ALL", "HOTSPOT", "MUTATION", "CAPACITY", "SHORTAGE"].map(filter => (
                <button
                  key={filter}
                  onClick={() => setActiveFilter(filter)}
                  className={`py-1.5 rounded text-center truncate border transition-all ${
                    activeFilter === filter
                      ? "bg-[#0F4C81] border-[#0F4C81] text-white font-bold"
                      : "bg-slate-50 border-slate-200 text-slate-500 hover:bg-slate-100"
                  }`}
                >
                  {filter === "CAPACITY" ? "ICU" : filter === "SHORTAGE" ? "GEAR" : filter}
                </button>
              ))}
            </div>
          </div>

          {/* Chronological Alerts List */}
          <div className="flex-1 bg-white border border-slate-200 rounded-lg shadow-sm overflow-hidden flex flex-col">
            <div className="flex-1 overflow-y-auto p-3.5 flex flex-col gap-2.5">
              <AnimatePresence initial={false}>
                {filteredAlerts.length > 0 ? (
                  filteredAlerts.map(alert => (
                    <motion.div
                      key={alert.id}
                      layout
                      initial={{ opacity: 0, y: 10 }}
                      animate={{ opacity: 1, y: 0 }}
                      exit={{ opacity: 0 }}
                      onClick={() => alert.countryCode && onAlertClick(alert.countryCode)}
                      className={`p-3 rounded border border-slate-100 hover:border-slate-300 cursor-pointer transition-all flex flex-col gap-1.5 ${getSeverityStyles(
                        alert.severity
                      )}`}
                    >
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-1.5">
                          {getAlertIcon(alert.type, alert.severity)}
                          <span className="text-[9px] font-bold tracking-wider text-slate-500 uppercase">
                            {alert.type}
                          </span>
                        </div>
                        {alert.countryName && (
                          <span className="text-[8.5px] font-semibold text-[#0F4C81] bg-[#0F4C81]/10 px-1.5 py-0.5 rounded uppercase">
                            {alert.countryName}
                          </span>
                        )}
                      </div>

                      <div className="flex flex-col gap-0.5">
                        <h3 className="text-[10px] font-bold text-slate-800 tracking-tight leading-tight">
                          {alert.title}
                        </h3>
                        <p className="text-[9.5px] text-slate-500 leading-normal">
                          {alert.message}
                        </p>
                      </div>

                      <div className="flex items-center justify-between text-[8px] font-medium text-slate-400 border-t border-slate-100 pt-1.5 mt-0.5 uppercase">
                        <span>Sector: {alert.countryCode || "GLOBAL"}</span>
                        <span>
                          {new Date(alert.timestamp).toLocaleTimeString([], {
                            hour: "2-digit",
                            minute: "2-digit"
                          })}{" "}
                          UTC
                        </span>
                      </div>
                    </motion.div>
                  ))
                ) : (
                  <div className="flex-grow flex flex-col items-center justify-center text-center p-6 gap-2 py-40">
                    <CheckCircle2 className="w-8 h-8 text-slate-300" />
                    <span className="text-[10px] text-slate-400 font-bold uppercase tracking-wider">
                      No Alerts Logged
                    </span>
                  </div>
                )}
              </AnimatePresence>
            </div>
            
            <div className="h-6 shrink-0 border-t border-slate-100 bg-slate-50 px-3 flex items-center justify-between text-[8px] text-slate-400 font-mono font-bold tracking-wider">
              <span>SCANNER STATUS: ONLINE</span>
              <span>SURVEILLANCE: ACTIVE</span>
            </div>
          </div>
        </>
      ) : (
        /* AI Disease Verification Panel */
        <div className="flex-1 bg-white border border-slate-200 rounded-lg shadow-sm overflow-hidden flex flex-col">
          
          <div className="p-3.5 border-b border-slate-100 flex items-center justify-between bg-slate-50/50 shrink-0">
            <span className="font-bold text-[10px] text-[#0F4C81] tracking-wider uppercase font-mono">
              AI Verification Pipeline
            </span>
            <button 
              onClick={() => refetchNews()}
              className="text-[8.5px] font-bold text-slate-500 hover:text-slate-800 uppercase flex items-center gap-1"
            >
              <RefreshCw className="w-2.5 h-2.5" /> Refresh
            </button>
          </div>

          <div className="flex-grow overflow-y-auto p-3.5 flex flex-col gap-3">
            {isLoadingNews ? (
              <div className="flex-grow flex flex-col items-center justify-center p-6 gap-2 py-40">
                <Loader2 className="w-6 h-6 animate-spin text-[#0F4C81]" />
                <span className="text-[9px] font-bold text-slate-400 uppercase">Fetching feeds...</span>
              </div>
            ) : newsReports.length > 0 ? (
              newsReports.map((report: any) => {
                const verifiedObj = verifications[report.id];
                return (
                  <div
                    key={report.id}
                    className="p-3 bg-white border border-slate-200 rounded-lg hover:border-slate-300 transition-all flex flex-col gap-2 shadow-sm"
                  >
                    {/* Source & Badge */}
                    <div className="flex items-start justify-between gap-2">
                      <span className="text-[9px] font-bold text-slate-400 uppercase tracking-tight truncate max-w-[130px]" title={report.source}>
                        {report.source}
                      </span>
                      {verifiedObj ? (
                        <span className={`text-[8px] font-bold px-1.5 py-0.5 rounded tracking-wide ${getVerificationBadgeStyles(verifiedObj.status)}`}>
                          {verifiedObj.status.replace("_", " ")}
                        </span>
                      ) : (
                        <span className="text-[8px] font-bold px-1.5 py-0.5 rounded bg-slate-100 text-slate-500 border border-slate-200">
                          UNVERIFIED
                        </span>
                      )}
                    </div>

                    {/* Headline */}
                    <div className="flex flex-col gap-0.5">
                      <h4 className="text-[10px] font-bold text-slate-800 leading-tight">
                        {report.title}
                      </h4>
                      <p className="text-[9.5px] text-slate-500 leading-normal line-clamp-3">
                        {report.content}
                      </p>
                    </div>

                    {/* Meta stats */}
                    <div className="grid grid-cols-2 gap-2 text-[9px] bg-slate-50 p-2 rounded text-slate-600 font-sans">
                      <div>
                        <span className="text-slate-400 font-medium uppercase text-[8px] block">Disease</span>
                        <span className="font-bold text-slate-700">{report.disease || "Unknown"}</span>
                      </div>
                      <div>
                        <span className="text-slate-400 font-medium uppercase text-[8px] block">Location</span>
                        <span className="font-bold text-slate-700">{report.country || "Global"}</span>
                      </div>
                      {report.reported_cases !== null && (
                        <div>
                          <span className="text-slate-400 font-medium uppercase text-[8px] block">Cases</span>
                          <span className="font-bold text-[#ED6C02]">{report.reported_cases}</span>
                        </div>
                      )}
                      {report.reported_deaths !== null && (
                        <div>
                          <span className="text-slate-400 font-medium uppercase text-[8px] block">Deaths</span>
                          <span className="font-bold text-[#D32F2F]">{report.reported_deaths}</span>
                        </div>
                      )}
                    </div>

                    {/* Verify Action / Confidence Output */}
                    <div className="flex items-center justify-between border-t border-slate-100 pt-2 mt-1">
                      <span className="text-[8px] text-slate-400 font-mono">
                        {new Date(report.publication_date).toLocaleDateString()}
                      </span>
                      {verifiedObj ? (
                        <div className="flex items-center gap-1.5">
                          <span className="text-[8.5px] text-slate-500">
                            Confidence: <strong className="text-slate-700">{verifiedObj.confidence_score}%</strong>
                          </span>
                        </div>
                      ) : (
                        <button
                          onClick={(e) => handleVerifyReport(e, report.id)}
                          disabled={verifyingId !== null}
                          className="h-6.5 px-2 bg-[#0F4C81] hover:bg-[#0A3D69] text-white rounded text-[8.5px] font-bold uppercase transition-all flex items-center gap-1 disabled:opacity-50"
                        >
                          {verifyingId === report.id ? (
                            <>
                              <Loader2 className="w-2.5 h-2.5 animate-spin" /> Verifying
                            </>
                          ) : (
                            <>
                              <Sparkles className="w-2.5 h-2.5" /> AI Verify
                            </>
                          )}
                        </button>
                      )}
                    </div>
                  </div>
                );
              })
            ) : (
              <div className="flex-grow flex flex-col items-center justify-center text-center p-6 gap-2 py-40">
                <Globe className="w-8 h-8 text-slate-300" />
                <span className="text-[9.5px] text-slate-400 font-bold uppercase tracking-wider">
                  No Disease Reports Found
                </span>
              </div>
            )}
          </div>

          <div className="h-6 shrink-0 border-t border-slate-100 bg-slate-50 px-3 flex items-center justify-between text-[8px] text-slate-400 font-mono font-bold tracking-wider">
            <span>VERIFIER ENGINE: STANDBY</span>
            <span>CONFIDENCE COMPLIANT</span>
          </div>
        </div>
      )}
    </div>
  );
}
