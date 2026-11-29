"use client";

import React, { useMemo, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Activity,
  AlertTriangle,
  Bot,
  Database,
  Filter,
  Globe,
  ShieldAlert,
  Users,
} from "lucide-react";

import ThreatBanner from "./ThreatBanner";
import WorldMap from "./WorldMap";
import OutbreakFeed, { AlertItem } from "./OutbreakFeed";
import ForecastPanel from "./ForecastPanel";
import HealthcareCapacity from "./HealthcareCapacity";
import VaccineIntelligence from "./VaccineIntelligence";
import TimelineControl from "./TimelineControl";
import RiskExplanationPanel from "./RiskExplanationPanel";
import DataSourcesPanel from "./DataSourcesPanel";
import ChatTerminal from "./Advisor/ChatTerminal";
import {
  fetchEOC,
  type CountryRecord,
  type IngestionStatusResponse,
  type LiveOutbreakRecord,
  type RiskScoreRecord,
} from "@/lib/api";

interface SituationRoomProps {
  token: string;
}

export default function SituationRoom({ token }: SituationRoomProps) {
  const queryClient = useQueryClient();

  const [selectedCountryCode, setSelectedCountryCode] = useState<string>("USA");
  const [threatFilter, setThreatFilter] = useState<string>("ALL");
  const [diseaseFilter, setDiseaseFilter] = useState<string>("ALL");
  const [timeWindowDays, setTimeWindowDays] = useState<number>(30);
  const [currentTimelineIndex, setCurrentTimelineIndex] = useState<number | null>(null);

  const [showVaxIntel, setShowVaxIntel] = useState<boolean>(true);
  const [showHcIntel, setShowHcIntel] = useState<boolean>(true);
  const [showSourcesDrawer, setShowSourcesDrawer] = useState<boolean>(false);
  const [showAdvisor, setShowAdvisor] = useState<boolean>(false);

  // 1. Countries List
  const { data: countries = [], isLoading: isLoadingCountries } = useQuery<CountryRecord[]>({
    queryKey: ["countries"],
    queryFn: () => fetchEOC<CountryRecord[]>("/api/countries?limit=250", token),
    staleTime: 60000,
  });

  // 2. Live Global Outbreak Telemetry
  const {
    data: liveOutbreaks = [],
    isLoading: isLoadingLive,
    isError: isErrorLive,
    isFetching: isFetchingLive,
    refetch: refetchLive,
  } = useQuery<LiveOutbreakRecord[]>({
    queryKey: ["liveOutbreaks"],
    queryFn: () => fetchEOC<LiveOutbreakRecord[]>("/api/outbreaks/live", token),
    refetchInterval: 45000,
  });

  // 3. Risk Scores
  const { data: riskScores = [] } = useQuery<RiskScoreRecord[]>({
    queryKey: ["riskScores"],
    queryFn: () => fetchEOC<RiskScoreRecord[]>("/api/risk-scores?limit=250", token),
    refetchInterval: 45000,
  });

  // 4. Alerts Feed
  const {
    data: rawAlerts = [],
    isLoading: isLoadingAlerts,
    isError: isErrorAlerts,
    refetch: refetchAlerts,
  } = useQuery<any[]>({
    queryKey: ["alerts"],
    queryFn: () => fetchEOC<any[]>("/api/alerts?limit=100", token),
    refetchInterval: 30000,
  });

  // 5. Data Source Freshness & Availability
  const {
    data: ingestionStatus,
    isLoading: isLoadingSources,
    isError: isErrorSources,
    refetch: refetchSources,
  } = useQuery<IngestionStatusResponse>({
    queryKey: ["ingestionStatus"],
    queryFn: () => fetchEOC<IngestionStatusResponse>("/api/ingestion/status", token),
    refetchInterval: 60000,
  });

  // Ensure selectedCountryCode falls back gracefully to first available country if USA isn't in DB
  const effectiveCountryCode = useMemo(() => {
    if (countries.some((c) => c.code === selectedCountryCode)) return selectedCountryCode;
    return countries[0]?.code || selectedCountryCode;
  }, [countries, selectedCountryCode]);

  const selectedCountryName = useMemo(() => {
    const found = countries.find((c) => c.code === effectiveCountryCode);
    if (found) return found.name;
    const fromLive = liveOutbreaks.find((o) => o.country_code === effectiveCountryCode);
    return fromLive?.country_name || effectiveCountryCode;
  }, [countries, liveOutbreaks, effectiveCountryCode]);

  // 6. Selected Country Pandemic History
  const { data: pandemicHistory = [], isLoading: isLoadingHistory } = useQuery<any[]>({
    queryKey: ["countryHistory", effectiveCountryCode],
    queryFn: () => fetchEOC<any[]>(`/api/pandemic/country/${effectiveCountryCode}?limit=200`, token),
    enabled: Boolean(effectiveCountryCode),
  });

  // 7. Selected Country Vaccine History
  const { data: vaccineHistory = [], isLoading: isLoadingVax } = useQuery<any[]>({
    queryKey: ["vaccineHistory", effectiveCountryCode],
    queryFn: () => fetchEOC<any[]>(`/api/vaccines/country/${effectiveCountryCode}?limit=200`, token),
    enabled: Boolean(effectiveCountryCode),
  });

  // 8. Selected Country Healthcare Capacity
  const {
    data: healthcareHistory = [],
    isLoading: isLoadingHc,
    isError: isErrorHc,
  } = useQuery<any[]>({
    queryKey: ["healthcareHistory", effectiveCountryCode],
    queryFn: () => fetchEOC<any[]>(`/api/healthcare/country/${effectiveCountryCode}?limit=200`, token),
    enabled: Boolean(effectiveCountryCode),
  });

  // 9. Selected Country Forecasts
  const { data: forecasts = [], refetch: refetchForecasts } = useQuery<any[]>({
    queryKey: ["forecasts", effectiveCountryCode],
    queryFn: () => fetchEOC<any[]>(`/api/forecast/country/${effectiveCountryCode}`, token),
    enabled: Boolean(effectiveCountryCode),
  });

  // Derived Telemetry Maps
  const alerts: AlertItem[] = useMemo(() => {
    return rawAlerts.map((a) => ({
      id: a.id,
      countryCode: a.country_code,
      countryName: a.country_name,
      type: a.type,
      severity: a.severity,
      title: a.title,
      message: a.message,
      timestamp: a.timestamp,
      isResolved: a.is_resolved,
    }));
  }, [rawAlerts]);

  const countryThreatLevels = useMemo(() => {
    const map: Record<string, string> = {};
    liveOutbreaks.forEach((o) => {
      map[o.country_code] = o.threat_level;
    });
    return map;
  }, [liveOutbreaks]);

  const countryActiveCases = useMemo(() => {
    const map: Record<string, number> = {};
    liveOutbreaks.forEach((o) => {
      map[o.country_code] = o.active_cases;
    });
    return map;
  }, [liveOutbreaks]);

  const countryRiskMap = useMemo(() => {
    const map: Record<string, number> = {};
    riskScores.forEach((r) => {
      map[r.country_code] = r.overall_risk_score;
    });
    return map;
  }, [riskScores]);

  const timelineDates = useMemo(() => {
    return pandemicHistory.map((p) => String(p.date));
  }, [pandemicHistory]);

  const safeTimelineIdx =
    timelineDates.length > 0
      ? Math.min(Math.max(0, currentTimelineIndex ?? timelineDates.length - 1), timelineDates.length - 1)
      : 0;

  // Global KPI Computations strictly from real DB records
  const globalActiveCases = useMemo(
    () => liveOutbreaks.reduce((acc, o) => acc + (o.active_cases || 0), 0),
    [liveOutbreaks]
  );
  const globalCumulativeDeaths = useMemo(
    () => liveOutbreaks.reduce((acc, o) => acc + (o.cumulative_deaths || 0), 0),
    [liveOutbreaks]
  );
  const activeHotspotsCount = useMemo(
    () =>
      liveOutbreaks.filter(
        (o) =>
          o.threat_level?.toUpperCase() === "CRITICAL" ||
          o.threat_level?.toUpperCase() === "HIGH"
      ).length,
    [liveOutbreaks]
  );
  const globalThreatIndex = useMemo(() => {
    if (riskScores.length === 0) return 0;
    const sum = riskScores.reduce((acc, r) => acc + (r.overall_risk_score || 0), 0);
    return sum / riskScores.length;
  }, [riskScores]);

  const latestHc = healthcareHistory[healthcareHistory.length - 1] || null;
  const activeCountryRisk = countryRiskMap[effectiveCountryCode];

  const handleRefreshAll = async () => {
    await Promise.all([
      refetchLive(),
      refetchAlerts(),
      refetchSources(),
      refetchForecasts(),
      queryClient.invalidateQueries({ queryKey: ["riskScores"] }),
      queryClient.invalidateQueries({ queryKey: ["countryHistory", effectiveCountryCode] }),
      queryClient.invalidateQueries({ queryKey: ["vaccineHistory", effectiveCountryCode] }),
      queryClient.invalidateQueries({ queryKey: ["healthcareHistory", effectiveCountryCode] }),
      queryClient.invalidateQueries({ queryKey: ["riskExplain", effectiveCountryCode] }),
      queryClient.invalidateQueries({ queryKey: ["mlAnomalies", effectiveCountryCode] }),
    ]);
  };

  return (
    <div className="min-h-screen bg-[#060D1A] text-slate-100 flex flex-col">
      {/* Sticky Command Header */}
      <ThreatBanner
        selectedCountryName={selectedCountryName}
        selectedCountryCode={effectiveCountryCode}
        globalThreatIndex={globalThreatIndex}
        activeHotspotsCount={activeHotspotsCount}
        monitoredCountriesCount={countries.length || liveOutbreaks.length}
        activeAlertsCount={alerts.length}
        availableSourcesCount={ingestionStatus?.available_sources ?? 0}
        totalSourcesCount={ingestionStatus?.total_sources ?? 0}
        lastUpdatedTimestamp={ingestionStatus?.last_successful_global_sync ?? null}
        showVaxIntel={showVaxIntel}
        onVaxIntelToggle={() => setShowVaxIntel((v) => !v)}
        showHcIntel={showHcIntel}
        onHcIntelToggle={() => setShowHcIntel((v) => !v)}
        showAdvisor={showAdvisor}
        onAdvisorToggle={() => setShowAdvisor((v) => !v)}
        showSourcesDrawer={showSourcesDrawer}
        onSourcesToggle={() => setShowSourcesDrawer((v) => !v)}
        onRefreshAll={handleRefreshAll}
        isRefreshing={isFetchingLive}
      />

      {/* Main Command Workspace */}
      <main className="max-w-[1680px] w-full mx-auto px-3 sm:px-5 py-4 flex flex-col gap-4 flex-1">
        {/* Global Sync / API Connection Error Banner */}
        {isErrorLive && (
          <div className="p-3 rounded-lg border border-rose-500/40 bg-rose-500/10 text-rose-200 text-xs flex items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-rose-400 shrink-0" />
              <span>
                Unable to retrieve live outbreak telemetry from backend API. Verify the FastAPI server is running.
              </span>
            </div>
            <button
              type="button"
              onClick={() => handleRefreshAll()}
              className="px-3 py-1 rounded bg-rose-500/20 border border-rose-500/40 font-bold hover:bg-rose-500/30"
            >
              Retry
            </button>
          </div>
        )}

        {/* Collapsible Data Sources & Freshness Monitor */}
        {showSourcesDrawer && (
          <DataSourcesPanel
            ingestionStatus={ingestionStatus}
            isLoading={isLoadingSources}
            isError={isErrorSources}
            onRetry={() => refetchSources()}
            onClose={() => setShowSourcesDrawer(false)}
          />
        )}

        {/* Row 1: Functional Command Filters + Global Overview KPIs */}
        <section className="grid grid-cols-1 xl:grid-cols-12 gap-4 items-stretch">
          {/* Command Filter Bar */}
          <div className="xl:col-span-5 eoc-panel p-3.5 flex flex-col justify-between gap-2.5">
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-bold uppercase tracking-wider text-cyan-300 flex items-center gap-1.5">
                <Filter className="w-3.5 h-3.5" /> Global Situation Filters
              </span>
              <span className="tech-mono text-[10px] text-slate-400">
                Window: {timeWindowDays === 0 ? "ALL HISTORY" : `LAST ${timeWindowDays} DAYS`}
              </span>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2 text-xs">
              <div>
                <label className="text-[10px] text-slate-400 block mb-1">Active Sector / Country</label>
                <select
                  aria-label="Select Country"
                  value={effectiveCountryCode}
                  onChange={(e) => {
                    setSelectedCountryCode(e.target.value);
                    setCurrentTimelineIndex(null);
                  }}
                  className="w-full bg-[#060D1A] border border-[#1E2E4A] rounded px-2.5 py-1.5 text-slate-100 focus:outline-none focus:border-cyan-400"
                >
                  {countries.length === 0 ? (
                    <option value={effectiveCountryCode}>{effectiveCountryCode}</option>
                  ) : (
                    countries.map((c) => (
                      <option key={c.code} value={c.code}>
                        {c.name} ({c.code})
                      </option>
                    ))
                  )}
                </select>
              </div>

              <div>
                <label className="text-[10px] text-slate-400 block mb-1">Threat Tier Filter</label>
                <select
                  aria-label="Filter Threat Level"
                  value={threatFilter}
                  onChange={(e) => setThreatFilter(e.target.value)}
                  className="w-full bg-[#060D1A] border border-[#1E2E4A] rounded px-2.5 py-1.5 text-slate-100 focus:outline-none focus:border-cyan-400"
                >
                  {["ALL", "CRITICAL", "HIGH", "ELEVATED", "LOW"].map((lvl) => (
                    <option key={lvl} value={lvl}>
                      {lvl === "ALL" ? "All Threat Tiers" : lvl}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="text-[10px] text-slate-400 block mb-1">Source Freshness</label>
                <button
                  type="button"
                  onClick={() => setShowSourcesDrawer((s) => !s)}
                  className="w-full bg-[#060D1A] border border-[#1E2E4A] hover:border-cyan-400 rounded px-2.5 py-1.5 text-left flex items-center justify-between text-slate-200"
                >
                  <span className="truncate flex items-center gap-1.5">
                    <Database className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
                    {ingestionStatus
                      ? `${ingestionStatus.available_sources}/${ingestionStatus.total_sources} Feeds`
                      : "Inspect Sources"}
                  </span>
                </button>
              </div>
            </div>
          </div>

          {/* 4 Global Overview KPI Cards */}
          <div className="xl:col-span-7 grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div className="eoc-panel p-3 flex flex-col justify-between">
              <span className="text-[10px] font-bold uppercase text-slate-400 flex items-center gap-1">
                <Globe className="w-3.5 h-3.5 text-cyan-400" /> Monitored Sectors
              </span>
              <span className="tech-mono text-2xl font-extrabold text-slate-100 mt-1">
                {countries.length || liveOutbreaks.length || "—"}
              </span>
              <span className="text-[10px] text-slate-400">
                {activeHotspotsCount} High/Critical zones
              </span>
            </div>

            <div className="eoc-panel p-3 flex flex-col justify-between">
              <span className="text-[10px] font-bold uppercase text-slate-400 flex items-center gap-1">
                <Activity className="w-3.5 h-3.5 text-amber-400" /> Global Active Cases
              </span>
              <span className="tech-mono text-xl sm:text-2xl font-extrabold text-amber-300 mt-1">
                {isLoadingLive ? "..." : globalActiveCases.toLocaleString()}
              </span>
              <span className="text-[10px] text-slate-400">Reported across DB feeds</span>
            </div>

            <div className="eoc-panel p-3 flex flex-col justify-between">
              <span className="text-[10px] font-bold uppercase text-slate-400 flex items-center gap-1">
                <Users className="w-3.5 h-3.5 text-rose-400" /> Cumulative Deaths
              </span>
              <span className="tech-mono text-xl sm:text-2xl font-extrabold text-rose-400 mt-1">
                {isLoadingLive ? "..." : globalCumulativeDeaths.toLocaleString()}
              </span>
              <span className="text-[10px] text-slate-400">Verified database totals</span>
            </div>

            <div className="eoc-panel p-3 flex flex-col justify-between">
              <span className="text-[10px] font-bold uppercase text-slate-400 flex items-center gap-1">
                <ShieldAlert className="w-3.5 h-3.5 text-cyan-400" /> {effectiveCountryCode} Risk Score
              </span>
              <span className="tech-mono text-2xl font-extrabold text-cyan-300 mt-1">
                {activeCountryRisk !== undefined ? `${activeCountryRisk.toFixed(1)}` : "N/A"}
              </span>
              <span className="text-[10px] text-slate-400">Composite 0-100 index</span>
            </div>
          </div>
        </section>

        {/* Row 2: Primary Command Center Operations Grid (Map + Outbreaks/Anomalies + Country Intelligence) */}
        <section className="grid grid-cols-1 xl:grid-cols-12 gap-4 items-start">
          {/* Left: Surveillance Alerts, Multi-Disease Intel & Isolation Forest Anomalies */}
          <div className="xl:col-span-3 order-2 xl:order-1">
            <OutbreakFeed
              alerts={alerts}
              onAlertClick={(code) => {
                setSelectedCountryCode(code);
                setCurrentTimelineIndex(null);
              }}
              selectedCountryCode={effectiveCountryCode}
              selectedCountryName={selectedCountryName}
              token={token}
              diseaseFilter={diseaseFilter}
              onDiseaseFilterChange={setDiseaseFilter}
              isLoadingAlerts={isLoadingAlerts}
              isErrorAlerts={isErrorAlerts}
            />
          </div>

          {/* Center: Interactive World Outbreak Map + Historical Timeline */}
          <div className="xl:col-span-5 order-1 xl:order-2 flex flex-col gap-4">
            <WorldMap
              countries={countries}
              selectedCountryCode={effectiveCountryCode}
              onCountrySelect={(code) => {
                setSelectedCountryCode(code);
                setCurrentTimelineIndex(null);
              }}
              countryThreatLevels={countryThreatLevels}
              countryActiveCases={countryActiveCases}
              countryRiskScores={countryRiskMap}
              threatFilter={threatFilter}
              isLoading={isLoadingCountries || isLoadingLive}
            />

            <TimelineControl
              dates={timelineDates}
              currentIndex={safeTimelineIdx}
              onIndexChange={setCurrentTimelineIndex}
              timeWindowDays={timeWindowDays}
              onTimeWindowChange={setTimeWindowDays}
            />
          </div>

          {/* Right: Country Intelligence, ML Forecasts & Genomic Variants */}
          <div className="xl:col-span-4 order-3">
            <ForecastPanel
              countryCode={effectiveCountryCode}
              countryName={selectedCountryName}
              pandemicHistory={pandemicHistory}
              vaccineHistory={vaccineHistory}
              forecasts={forecasts}
              onRefreshForecasts={() => refetchForecasts()}
              token={token}
              timeWindowDays={timeWindowDays}
              isLoadingHistory={isLoadingHistory}
            />
          </div>
        </section>

        {/* Row 3: Transparent Risk Factor Attribution */}
        <section>
          <RiskExplanationPanel
            selectedCountryCode={effectiveCountryCode}
            selectedCountryName={selectedCountryName}
            riskScores={riskScores}
            onCountrySelect={(code) => {
              setSelectedCountryCode(code);
              setCurrentTimelineIndex(null);
            }}
            token={token}
          />
        </section>

        {/* Row 4: Healthcare Capacity & Vaccine Intelligence Dashboards */}
        {showHcIntel && (
          <section>
            <HealthcareCapacity
              countryCode={effectiveCountryCode}
              countryName={selectedCountryName}
              totalIcuBeds={latestHc?.total_icu_beds ?? 0}
              occupiedIcuBeds={latestHc?.occupied_icu_beds ?? 0}
              ventilatorUtilizationRate={latestHc?.ventilator_utilization_rate ?? 0}
              ppeSupplyDays={latestHc?.ppe_supply_days ?? null}
              healthcareWorkersInfected={latestHc?.healthcare_workers_infected ?? 0}
              hospitalStressIndex={latestHc?.hospital_stress_index ?? 0}
              history={healthcareHistory}
              isLoading={isLoadingHc}
              isError={isErrorHc}
              onClose={() => setShowHcIntel(false)}
            />
          </section>
        )}

        {showVaxIntel && (
          <section>
            <VaccineIntelligence
              countryCode={effectiveCountryCode}
              countryName={selectedCountryName}
              vaccineHistory={vaccineHistory}
              countries={countries}
              token={token}
              isLoading={isLoadingVax}
              onClose={() => setShowVaxIntel(false)}
            />
          </section>
        )}
      </main>

      {/* AI Pandemic Advisor Drawer Modal */}
      {showAdvisor && (
        <ChatTerminal
          onClose={() => setShowAdvisor(false)}
          selectedCountryName={selectedCountryName}
          selectedCountryCode={effectiveCountryCode}
          token={token}
        />
      )}

      {/* Floating Quick Action to launch AI Advisor */}
      {!showAdvisor && (
        <button
          type="button"
          onClick={() => setShowAdvisor(true)}
          className="fixed bottom-5 right-5 z-40 px-4 py-2.5 rounded-full bg-[#0B1526] hover:bg-[#111E33] border border-cyan-500/50 text-cyan-200 shadow-2xl flex items-center gap-2 text-xs font-bold transition-transform hover:scale-105"
        >
          <Bot className="w-4 h-4 text-cyan-400" />
          AI Pandemic Advisor
        </button>
      )}
    </div>
  );
}
