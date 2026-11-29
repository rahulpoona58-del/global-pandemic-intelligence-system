"use client";

import React, { useState, useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  ExternalLink,
  Filter,
  Globe,
  Info,
  Loader2,
  Radar,
  RefreshCw,
  ShieldAlert,
  Sparkles,
  Zap,
} from "lucide-react";
import { fetchEOC } from "@/lib/api";

export interface AlertItem {
  id: string;
  countryCode: string | null;
  countryName?: string | null;
  type: "HOTSPOT" | "MUTATION" | "CAPACITY" | "SHORTAGE" | "SYSTEM" | string;
  severity: "CRITICAL" | "HIGH" | "MEDIUM" | "LOW" | string;
  title: string;
  message: string;
  timestamp: string;
  isResolved?: boolean;
}

interface OutbreakFeedProps {
  alerts: AlertItem[];
  onAlertClick: (countryCode: string) => void;
  selectedCountryCode: string;
  selectedCountryName: string;
  token: string;
  diseaseFilter?: string;
  onDiseaseFilterChange?: (disease: string) => void;
  isLoadingAlerts?: boolean;
  isErrorAlerts?: boolean;
}

interface IngestionPublicRecord {
  id: string;
  source_name: string;
  source_url: string | null;
  collected_at: string;
  observation_date: string;
  country_code: string | null;
  country_or_region: string;
  disease: string;
  pathogen: string | null;
  new_cases: number | null;
  cumulative_cases: number | null;
  new_deaths: number | null;
  cumulative_deaths: number | null;
}

interface AnomalyResponse {
  success: boolean;
  country_code: string;
  country_name: string;
  evaluated_days: number;
  flagged_anomalies_count: number;
  outbreak_signals_count: number;
  non_outbreak_anomalies_count: number;
  disclaimer?: string;
  anomalies: Array<{
    date: string;
    anomaly_score: number;
    anomaly_category: string;
    is_outbreak_signal: boolean;
    classification_reason: string;
    severity: string;
    detector_summary: string;
    feature_drivers?: Record<string, any>;
  }>;
}

export default function OutbreakFeed({
  alerts,
  onAlertClick,
  selectedCountryCode,
  selectedCountryName,
  token,
  diseaseFilter = "ALL",
  onDiseaseFilterChange,
  isLoadingAlerts = false,
  isErrorAlerts = false,
}: OutbreakFeedProps) {
  const [feedTab, setFeedTab] = useState<"ALERTS" | "DISEASE_INTEL" | "ANOMALIES">("ALERTS");
  const [typeFilter, setTypeFilter] = useState<string>("ALL");
  const [severityFilter, setSeverityFilter] = useState<string>("ALL");
  const [sourceFilter, setSourceFilter] = useState<string>("ALL");
  const [verifyingId, setVerifyingId] = useState<string | null>(null);
  const [verifyError, setVerifyError] = useState<string | null>(null);

  // Disease News Feed
  const {
    data: newsReports = [],
    isLoading: isLoadingNews,
    isError: isErrorNews,
    refetch: refetchNews,
  } = useQuery({
    queryKey: ["diseaseNews"],
    queryFn: () => fetchEOC<any[]>("/api/news?limit=40", token),
    refetchInterval: 60000,
    enabled: feedTab === "DISEASE_INTEL",
  });

  // Normalized Multi-Disease Public Health Records
  const {
    data: publicRecords = [],
    isLoading: isLoadingRecords,
    isError: isErrorRecords,
    refetch: refetchRecords,
  } = useQuery({
    queryKey: ["ingestionPublicRecords", diseaseFilter],
    queryFn: () => {
      const qs = new URLSearchParams({ limit: "40" });
      if (diseaseFilter && diseaseFilter !== "ALL") {
        qs.set("disease", diseaseFilter);
      }
      return fetchEOC<IngestionPublicRecord[]>(`/api/ingestion/records?${qs.toString()}`, token);
    },
    refetchInterval: 60000,
    enabled: feedTab === "DISEASE_INTEL",
  });

  // Verification History
  const { data: verificationHistory = [], refetch: refetchVerifications } = useQuery({
    queryKey: ["verificationHistory"],
    queryFn: () => fetchEOC<any[]>("/api/verification/history", token),
    enabled: feedTab === "DISEASE_INTEL",
  });

  // Isolation Forest Anomaly Detection for active country
  const {
    data: anomalyData,
    isLoading: isLoadingAnomalies,
    isError: isErrorAnomalies,
    error: anomalyError,
    refetch: refetchAnomalies,
  } = useQuery<AnomalyResponse>({
    queryKey: ["mlAnomalies", selectedCountryCode],
    queryFn: () => fetchEOC<AnomalyResponse>(`/api/ml/anomalies/${selectedCountryCode}`, token),
    enabled: feedTab === "ANOMALIES" && Boolean(selectedCountryCode),
    retry: 1,
  });

  const verificationsMap = useMemo(() => {
    const map: Record<string, any> = {};
    verificationHistory.forEach((v: any) => {
      if (v.news_report_id) map[v.news_report_id] = v;
    });
    return map;
  }, [verificationHistory]);

  const handleVerifyReport = async (e: React.MouseEvent, reportId: string) => {
    e.stopPropagation();
    setVerifyError(null);
    setVerifyingId(reportId);
    try {
      await fetchEOC("/api/verify", token, {
        method: "POST",
        body: JSON.stringify({ news_report_id: reportId }),
      });
      await refetchVerifications();
    } catch (err: any) {
      setVerifyError(err?.message || "Verification pipeline request failed.");
    } finally {
      setVerifyingId(null);
    }
  };

  const filteredAlerts = useMemo(() => {
    return alerts.filter((a) => {
      const matchType = typeFilter === "ALL" || a.type?.toUpperCase() === typeFilter;
      const matchSev = severityFilter === "ALL" || a.severity?.toUpperCase() === severityFilter;
      return matchType && matchSev;
    });
  }, [alerts, typeFilter, severityFilter]);

  const availableDiseases = useMemo(() => {
    const set = new Set<string>();
    newsReports.forEach((n: any) => {
      if (n.disease) set.add(String(n.disease));
    });
    publicRecords.forEach((r) => {
      if (r.disease) set.add(String(r.disease));
    });
    return ["ALL", ...Array.from(set).sort()];
  }, [newsReports, publicRecords]);

  const availableSources = useMemo(() => {
    const set = new Set<string>();
    newsReports.forEach((n: any) => {
      if (n.source) set.add(String(n.source));
    });
    publicRecords.forEach((r) => {
      if (r.source_name) set.add(String(r.source_name));
    });
    return ["ALL", ...Array.from(set).sort()];
  }, [newsReports, publicRecords]);

  const filteredNews = useMemo(() => {
    return newsReports.filter((n: any) => {
      const matchDis =
        diseaseFilter === "ALL" ||
        (n.disease && String(n.disease).toLowerCase().includes(diseaseFilter.toLowerCase()));
      const matchSrc = sourceFilter === "ALL" || n.source === sourceFilter;
      return matchDis && matchSrc;
    });
  }, [newsReports, diseaseFilter, sourceFilter]);

  const filteredPublicRecords = useMemo(() => {
    return publicRecords.filter((r) => {
      const matchSrc = sourceFilter === "ALL" || r.source_name === sourceFilter;
      return matchSrc;
    });
  }, [publicRecords, sourceFilter]);

  const getSeverityBadge = (severity: string) => {
    const s = (severity || "").toUpperCase();
    if (s === "CRITICAL") return "bg-rose-500/15 text-rose-300 border-rose-500/40";
    if (s === "HIGH") return "bg-amber-500/15 text-amber-300 border-amber-500/40";
    if (s === "MEDIUM" || s === "ELEVATED") return "bg-cyan-500/15 text-cyan-300 border-cyan-500/40";
    return "bg-emerald-500/15 text-emerald-300 border-emerald-500/40";
  };

  const getAlertIcon = (type: string, severity: string) => {
    const t = (type || "").toUpperCase();
    const s = (severity || "").toUpperCase();
    if (t === "MUTATION") return <Zap className="w-3.5 h-3.5 text-amber-400" />;
    if (t === "CAPACITY" || t === "SHORTAGE") return <ShieldAlert className="w-3.5 h-3.5 text-rose-400" />;
    if (s === "CRITICAL") return <AlertTriangle className="w-3.5 h-3.5 text-rose-400" />;
    return <Activity className="w-3.5 h-3.5 text-cyan-400" />;
  };

  return (
    <div className="eoc-panel flex flex-col h-[560px] lg:h-[680px] overflow-hidden">
      {/* Navigation Tabs */}
      <div className="p-2 border-b border-[#1E2E4A] bg-[#060D1A]/80 grid grid-cols-3 gap-1 shrink-0">
        <button
          type="button"
          onClick={() => setFeedTab("ALERTS")}
          className={`py-2 px-2 rounded-md text-[11px] font-bold tracking-wide transition-colors flex items-center justify-center gap-1.5 ${
            feedTab === "ALERTS"
              ? "bg-cyan-500/20 text-cyan-300 border border-cyan-500/40"
              : "text-slate-400 hover:text-slate-200 hover:bg-[#111E33]"
          }`}
        >
          <AlertTriangle className="w-3.5 h-3.5" />
          Alerts ({alerts.length})
        </button>
        <button
          type="button"
          onClick={() => setFeedTab("DISEASE_INTEL")}
          className={`py-2 px-2 rounded-md text-[11px] font-bold tracking-wide transition-colors flex items-center justify-center gap-1.5 ${
            feedTab === "DISEASE_INTEL"
              ? "bg-cyan-500/20 text-cyan-300 border border-cyan-500/40"
              : "text-slate-400 hover:text-slate-200 hover:bg-[#111E33]"
          }`}
        >
          <Globe className="w-3.5 h-3.5" />
          Outbreaks
        </button>
        <button
          type="button"
          onClick={() => setFeedTab("ANOMALIES")}
          className={`py-2 px-2 rounded-md text-[11px] font-bold tracking-wide transition-colors flex items-center justify-center gap-1.5 ${
            feedTab === "ANOMALIES"
              ? "bg-amber-500/20 text-amber-300 border border-amber-500/40"
              : "text-slate-400 hover:text-slate-200 hover:bg-[#111E33]"
          }`}
        >
          <Radar className="w-3.5 h-3.5" />
          Anomalies
        </button>
      </div>

      {/* TAB 1: SURVEILLANCE ALERTS */}
      {feedTab === "ALERTS" && (
        <div className="flex-1 flex flex-col overflow-hidden">
          <div className="p-3 border-b border-[#1E2E4A] bg-[#0B1526] flex flex-col gap-2 shrink-0">
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-bold uppercase tracking-wider text-slate-300 flex items-center gap-1.5">
                <Filter className="w-3.5 h-3.5 text-cyan-400" /> Alert Triage Filters
              </span>
              <span className="tech-mono text-[10px] text-slate-400">
                {filteredAlerts.length} / {alerts.length} shown
              </span>
            </div>

            <div className="grid grid-cols-5 gap-1 text-[10px] font-bold">
              {["ALL", "HOTSPOT", "MUTATION", "CAPACITY", "SHORTAGE"].map((f) => (
                <button
                  key={f}
                  type="button"
                  onClick={() => setTypeFilter(f)}
                  className={`py-1 rounded border truncate transition-colors ${
                    typeFilter === f
                      ? "bg-cyan-500/20 border-cyan-500/40 text-cyan-200"
                      : "bg-[#060D1A] border-[#1E2E4A] text-slate-400 hover:text-slate-200"
                  }`}
                >
                  {f === "CAPACITY" ? "ICU" : f === "SHORTAGE" ? "PPE" : f}
                </button>
              ))}
            </div>

            <div className="flex flex-wrap items-center gap-1.5 text-[10px]">
              <span className="text-slate-500 font-semibold">Severity:</span>
              {["ALL", "CRITICAL", "HIGH", "MEDIUM", "LOW"].map((sev) => (
                <button
                  key={sev}
                  type="button"
                  onClick={() => setSeverityFilter(sev)}
                  className={`px-2 py-0.5 rounded border font-semibold transition-colors ${
                    severityFilter === sev
                      ? "bg-[#111E33] border-cyan-400/50 text-cyan-200"
                      : "bg-[#060D1A] border-[#1E2E4A] text-slate-400 hover:text-slate-200"
                  }`}
                >
                  {sev}
                </button>
              ))}
            </div>
          </div>

          <div className="flex-1 overflow-y-auto p-3 flex flex-col gap-2.5">
            {isLoadingAlerts ? (
              <div className="flex-1 flex flex-col items-center justify-center gap-2 text-slate-400 py-16">
                <Loader2 className="w-6 h-6 animate-spin text-cyan-400" />
                <span className="text-xs font-mono">Loading surveillance alerts...</span>
              </div>
            ) : isErrorAlerts ? (
              <div className="p-4 rounded-lg border border-rose-500/30 bg-rose-500/10 text-rose-200 text-xs flex items-start gap-2">
                <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5 text-rose-400" />
                <span>Unable to retrieve alerts from backend API. Check server connection.</span>
              </div>
            ) : filteredAlerts.length === 0 ? (
              <div className="flex-1 flex flex-col items-center justify-center text-center gap-2 py-16 text-slate-400">
                <CheckCircle2 className="w-7 h-7 text-emerald-400/70" />
                <p className="text-xs font-semibold text-slate-300">No Alerts Match Current Filters</p>
                <p className="text-[11px] text-slate-500">
                  Adjust category or severity filters to view logged sector alerts.
                </p>
              </div>
            ) : (
              filteredAlerts.map((alert) => (
                <button
                  key={alert.id}
                  type="button"
                  onClick={() => alert.countryCode && onAlertClick(alert.countryCode)}
                  className="w-full text-left eoc-subcard p-3 hover:border-cyan-500/50 transition-colors flex flex-col gap-1.5"
                >
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-1.5">
                      {getAlertIcon(alert.type, alert.severity)}
                      <span className="text-[10px] font-bold uppercase tracking-wider text-slate-300">
                        {alert.type}
                      </span>
                    </div>
                    <div className="flex items-center gap-1.5">
                      {alert.countryName && (
                        <span className="text-[10px] px-1.5 py-0.5 rounded bg-[#111E33] border border-[#1E2E4A] text-cyan-300 font-semibold">
                          {alert.countryName}
                        </span>
                      )}
                      <span
                        className={`text-[9px] font-bold px-1.5 py-0.5 rounded border uppercase ${getSeverityBadge(
                          alert.severity
                        )}`}
                      >
                        {alert.severity}
                      </span>
                    </div>
                  </div>
                  <h4 className="text-xs font-bold text-slate-100 leading-snug">{alert.title}</h4>
                  <p className="text-[11px] text-slate-400 leading-relaxed">{alert.message}</p>
                  <div className="flex items-center justify-between text-[10px] text-slate-500 pt-1 border-t border-[#1E2E4A]/70">
                    <span className="tech-mono">SECTOR: {alert.countryCode || "GLOBAL"}</span>
                    <span className="tech-mono">
                      {alert.timestamp ? new Date(alert.timestamp).toLocaleString() : "Timestamp unavailable"}
                    </span>
                  </div>
                </button>
              ))
            )}
          </div>
        </div>
      )}

      {/* TAB 2: MULTI-DISEASE OUTBREAK MONITORING & VERIFICATION */}
      {feedTab === "DISEASE_INTEL" && (
        <div className="flex-1 flex flex-col overflow-hidden">
          <div className="p-3 border-b border-[#1E2E4A] bg-[#0B1526] flex flex-col gap-2 shrink-0">
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-bold uppercase tracking-wider text-cyan-300">
                WHO / CDC Disease Surveillance Feeds
              </span>
              <button
                type="button"
                onClick={() => {
                  refetchNews();
                  refetchRecords();
                }}
                className="text-[10px] font-semibold text-slate-300 hover:text-cyan-300 flex items-center gap-1 px-2 py-1 rounded border border-[#1E2E4A] bg-[#060D1A]"
              >
                <RefreshCw className="w-3 h-3" /> Sync Feeds
              </button>
            </div>

            <div className="grid grid-cols-2 gap-2 text-[11px]">
              <select
                aria-label="Filter by disease"
                value={diseaseFilter}
                onChange={(e) => onDiseaseFilterChange?.(e.target.value)}
                className="bg-[#060D1A] border border-[#1E2E4A] rounded px-2 py-1.5 text-slate-200 focus:outline-none focus:border-cyan-400"
              >
                {availableDiseases.map((d) => (
                  <option key={d} value={d}>
                    {d === "ALL" ? "All Diseases / Pathogens" : d}
                  </option>
                ))}
              </select>

              <select
                aria-label="Filter by source"
                value={sourceFilter}
                onChange={(e) => setSourceFilter(e.target.value)}
                className="bg-[#060D1A] border border-[#1E2E4A] rounded px-2 py-1.5 text-slate-200 focus:outline-none focus:border-cyan-400"
              >
                {availableSources.map((s) => (
                  <option key={s} value={s}>
                    {s === "ALL" ? "All Public Health Sources" : s}
                  </option>
                ))}
              </select>
            </div>

            {verifyError && (
              <div className="text-[10px] text-rose-300 bg-rose-500/10 border border-rose-500/30 rounded px-2 py-1">
                {verifyError}
              </div>
            )}
          </div>

          <div className="flex-1 overflow-y-auto p-3 flex flex-col gap-3">
            {isLoadingNews || isLoadingRecords ? (
              <div className="flex-1 flex flex-col items-center justify-center gap-2 py-16 text-slate-400">
                <Loader2 className="w-6 h-6 animate-spin text-cyan-400" />
                <span className="text-xs font-mono">Retrieving WHO/CDC disease outbreak feeds...</span>
              </div>
            ) : isErrorNews && isErrorRecords ? (
              <div className="p-4 rounded-lg border border-rose-500/30 bg-rose-500/10 text-rose-200 text-xs">
                Failed to retrieve live disease surveillance records from backend.
              </div>
            ) : filteredNews.length === 0 && filteredPublicRecords.length === 0 ? (
              <div className="flex-1 flex flex-col items-center justify-center text-center gap-2 py-16 text-slate-400">
                <Info className="w-7 h-7 text-slate-500" />
                <p className="text-xs font-semibold text-slate-300">No Disease Outbreak Records Match Filters</p>
                <p className="text-[11px] text-slate-500">Try clearing the disease or source filter.</p>
              </div>
            ) : (
              <>
                {/* WHO Disease Outbreak News & Surveillance Reports */}
                {filteredNews.map((report: any) => {
                  const verified = verificationsMap[report.id];
                  return (
                    <div key={report.id} className="eoc-subcard p-3 flex flex-col gap-2">
                      <div className="flex items-start justify-between gap-2">
                        <span className="text-[10px] font-bold uppercase tracking-wide text-cyan-300">
                          {report.source || "Official Feed"}
                        </span>
                        <span
                          className={`text-[9px] font-bold px-1.5 py-0.5 rounded border uppercase ${
                            verified
                              ? "bg-emerald-500/15 text-emerald-300 border-emerald-500/40"
                              : "bg-slate-800 text-slate-300 border-slate-700"
                          }`}
                        >
                          {verified ? `${verified.status} (${verified.confidence_score}%)` : "UNVERIFIED"}
                        </span>
                      </div>

                      <h4 className="text-xs font-bold text-slate-100 leading-snug">{report.title}</h4>
                      <p className="text-[11px] text-slate-400 line-clamp-3 leading-relaxed">
                        {report.content}
                      </p>

                      <div className="grid grid-cols-2 gap-2 bg-[#060D1A] border border-[#1E2E4A] rounded p-2 text-[10px]">
                        <div>
                          <span className="text-slate-500 block">Disease / Pathogen</span>
                          <span className="font-semibold text-slate-200">
                            {report.disease || "Unspecified"}
                            {report.pathogen ? ` (${report.pathogen})` : ""}
                          </span>
                        </div>
                        <div>
                          <span className="text-slate-500 block">Location</span>
                          <span className="font-semibold text-slate-200">
                            {[report.city, report.state, report.country].filter(Boolean).join(", ") || "Global"}
                          </span>
                        </div>
                        {report.reported_cases !== null && report.reported_cases !== undefined && (
                          <div>
                            <span className="text-slate-500 block">Reported Cases</span>
                            <span className="tech-mono font-bold text-amber-300">
                              {Number(report.reported_cases).toLocaleString()}
                            </span>
                          </div>
                        )}
                        {report.reported_deaths !== null && report.reported_deaths !== undefined && (
                          <div>
                            <span className="text-slate-500 block">Reported Deaths</span>
                            <span className="tech-mono font-bold text-rose-400">
                              {Number(report.reported_deaths).toLocaleString()}
                            </span>
                          </div>
                        )}
                      </div>

                      <div className="flex items-center justify-between pt-1 border-t border-[#1E2E4A]/70 text-[10px]">
                        <span className="tech-mono text-slate-400">
                          {report.publication_date
                            ? new Date(report.publication_date).toLocaleDateString()
                            : "Date N/A"}
                        </span>

                        <div className="flex items-center gap-2">
                          {report.url && (
                            <a
                              href={report.url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="text-cyan-400 hover:text-cyan-300 flex items-center gap-1 font-semibold"
                            >
                              Source <ExternalLink className="w-3 h-3" />
                            </a>
                          )}
                          {!verified && (
                            <button
                              type="button"
                              onClick={(e) => handleVerifyReport(e, report.id)}
                              disabled={verifyingId !== null}
                              className="px-2 py-1 rounded bg-cyan-500/20 hover:bg-cyan-500/30 border border-cyan-500/40 text-cyan-200 font-bold flex items-center gap-1 disabled:opacity-50"
                            >
                              {verifyingId === report.id ? (
                                <Loader2 className="w-3 h-3 animate-spin" />
                              ) : (
                                <Sparkles className="w-3 h-3" />
                              )}
                              Verify
                            </button>
                          )}
                        </div>
                      </div>
                    </div>
                  );
                })}

                {/* Normalized Multi-Disease Public Health Ingestion Records */}
                {filteredPublicRecords.slice(0, 15).map((rec) => (
                  <div key={rec.id} className="eoc-subcard p-3 flex flex-col gap-1.5">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-[10px] font-bold uppercase text-emerald-300">
                        {rec.source_name}
                      </span>
                      <span className="tech-mono text-[10px] text-slate-400">
                        Obs: {rec.observation_date}
                      </span>
                    </div>
                    <div className="flex items-center justify-between text-xs font-bold text-slate-100">
                      <span>{rec.disease}</span>
                      <span className="text-cyan-300">{rec.country_or_region}</span>
                    </div>
                    <div className="flex flex-wrap gap-3 text-[10px] text-slate-300 tech-mono">
                      {rec.new_cases !== null && <span>New Cases: {rec.new_cases.toLocaleString()}</span>}
                      {rec.cumulative_cases !== null && (
                        <span>Total Cases: {rec.cumulative_cases.toLocaleString()}</span>
                      )}
                      {rec.cumulative_deaths !== null && (
                        <span className="text-rose-300">Deaths: {rec.cumulative_deaths.toLocaleString()}</span>
                      )}
                    </div>
                    <div className="flex items-center justify-between text-[10px] text-slate-500 pt-1 border-t border-[#1E2E4A]/70">
                      <span>Collected: {new Date(rec.collected_at).toLocaleString()}</span>
                      {rec.source_url && (
                        <a
                          href={rec.source_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="text-cyan-400 hover:underline flex items-center gap-1"
                        >
                          Dataset <ExternalLink className="w-3 h-3" />
                        </a>
                      )}
                    </div>
                  </div>
                ))}
              </>
            )}
          </div>
        </div>
      )}

      {/* TAB 3: ISOLATION FOREST ANOMALY DETECTION */}
      {feedTab === "ANOMALIES" && (
        <div className="flex-1 flex flex-col overflow-hidden">
          <div className="p-3 border-b border-[#1E2E4A] bg-[#0B1526] flex items-center justify-between shrink-0">
            <div>
              <span className="text-[11px] font-bold uppercase tracking-wider text-amber-300 flex items-center gap-1.5">
                <Radar className="w-3.5 h-3.5" /> Anomaly Detection ({selectedCountryName})
              </span>
              <p className="text-[10px] text-slate-400">
                Isolation Forest differentiates true outbreak surges from reporting spikes
              </p>
            </div>
            <button
              type="button"
              onClick={() => refetchAnomalies()}
              className="text-[10px] font-semibold text-slate-300 hover:text-cyan-300 px-2 py-1 rounded border border-[#1E2E4A] bg-[#060D1A]"
            >
              <RefreshCw className="w-3 h-3" />
            </button>
          </div>

          <div className="flex-1 overflow-y-auto p-3 flex flex-col gap-3">
            {isLoadingAnomalies ? (
              <div className="flex-1 flex flex-col items-center justify-center gap-2 py-16 text-slate-400">
                <Loader2 className="w-6 h-6 animate-spin text-amber-400" />
                <span className="text-xs font-mono">Scanning multi-variate time series for anomalies...</span>
              </div>
            ) : isErrorAnomalies ? (
              <div className="p-4 rounded-lg border border-rose-500/30 bg-rose-500/10 text-rose-200 text-xs flex flex-col gap-1">
                <span className="font-bold">Anomaly Detection Unavailable</span>
                <span>{(anomalyError as Error)?.message || "Insufficient historical window for Isolation Forest."}</span>
              </div>
            ) : !anomalyData ? (
              <div className="text-xs text-slate-400 py-12 text-center">Select a country to evaluate anomalies.</div>
            ) : (
              <>
                <div className="grid grid-cols-3 gap-2">
                  <div className="eoc-subcard p-2 text-center">
                    <span className="text-[9px] text-slate-400 uppercase block">Evaluated Days</span>
                    <span className="tech-mono text-sm font-bold text-slate-100">
                      {anomalyData.evaluated_days}
                    </span>
                  </div>
                  <div className="eoc-subcard p-2 text-center border-rose-500/30">
                    <span className="text-[9px] text-slate-400 uppercase block">Outbreak Surges</span>
                    <span className="tech-mono text-sm font-bold text-rose-400">
                      {anomalyData.outbreak_signals_count}
                    </span>
                  </div>
                  <div className="eoc-subcard p-2 text-center border-amber-500/30">
                    <span className="text-[9px] text-slate-400 uppercase block">Reporting Spikes</span>
                    <span className="tech-mono text-sm font-bold text-amber-300">
                      {anomalyData.non_outbreak_anomalies_count}
                    </span>
                  </div>
                </div>

                {anomalyData.anomalies.length === 0 ? (
                  <div className="flex-1 flex flex-col items-center justify-center text-center gap-2 py-12 text-slate-400">
                    <CheckCircle2 className="w-7 h-7 text-emerald-400" />
                    <p className="text-xs font-semibold text-slate-200">No Statistical Anomalies Detected</p>
                    <p className="text-[11px] text-slate-500">
                      Observed case trajectories in {anomalyData.country_name} remain within baseline thresholds.
                    </p>
                  </div>
                ) : (
                  anomalyData.anomalies.map((anom, idx) => (
                    <div key={`${anom.date}-${idx}`} className="eoc-subcard p-3 flex flex-col gap-1.5">
                      <div className="flex items-center justify-between gap-2">
                        <span className="tech-mono text-[11px] font-bold text-slate-100">{anom.date}</span>
                        <span
                          className={`text-[9px] font-bold px-1.5 py-0.5 rounded border uppercase ${
                            anom.is_outbreak_signal
                              ? "bg-rose-500/20 text-rose-300 border-rose-500/40"
                              : "bg-amber-500/15 text-amber-300 border-amber-500/40"
                          }`}
                        >
                          {anom.is_outbreak_signal ? "OUTBREAK SIGNAL" : anom.anomaly_category}
                        </span>
                      </div>
                      <p className="text-[11px] text-slate-300 leading-relaxed">{anom.detector_summary}</p>
                      <p className="text-[10px] text-slate-400">{anom.classification_reason}</p>
                      <div className="flex items-center justify-between text-[10px] text-slate-500 pt-1 border-t border-[#1E2E4A]/70">
                        <span className="tech-mono">Score: {Number(anom.anomaly_score).toFixed(3)}</span>
                        <span className="font-semibold text-slate-300">Severity: {anom.severity}</span>
                      </div>
                    </div>
                  ))
                )}

                {anomalyData.disclaimer && (
                  <div className="text-[10px] text-slate-400 bg-[#060D1A] border border-[#1E2E4A] rounded p-2">
                    {anomalyData.disclaimer}
                  </div>
                )}
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
