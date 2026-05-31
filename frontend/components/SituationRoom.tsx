"use client";

import React, { useState, useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import ThreatBanner from "@/components/ThreatBanner";
import WorldMap from "@/components/WorldMap";
import OutbreakFeed, { SystemAlert } from "@/components/OutbreakFeed";
import ForecastPanel, { HistoricalDataPoint, ModelPrediction } from "@/components/ForecastPanel";
import TimelineControl from "@/components/TimelineControl";
import VaccineIntelligence from "@/components/VaccineIntelligence";
import HealthcareCapacity from "@/components/HealthcareCapacity";
import ChatTerminal from "@/components/Advisor/ChatTerminal";

// Constant baseline fallback dates
const FALLBACK_DATES = [
  "2026-04-30", "2026-05-01", "2026-05-02", "2026-05-03", "2026-05-04",
  "2026-05-05", "2026-05-06", "2026-05-07", "2026-05-08", "2026-05-09",
  "2026-05-10", "2026-05-11", "2026-05-12", "2026-05-13", "2026-05-14",
  "2026-05-15", "2026-05-16", "2026-05-17", "2026-05-18", "2026-05-19",
  "2026-05-20", "2026-05-21", "2026-05-22", "2026-05-23", "2026-05-24",
  "2026-05-25", "2026-05-26", "2026-05-27", "2026-05-28", "2026-05-29",
  "2026-05-30"
];

interface SituationRoomProps {
  token: string;
}

// REST fetching helper with bearer credentials checking
const fetchEOCData = async (endpoint: string, token: string) => {
  const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 
    (typeof window !== "undefined" 
      ? (window.location.hostname === "localhost" 
        ? "http://localhost:8000" 
        : "https://api-pandemic-intelligence.antigravity.app") 
      : "http://localhost:8000");

  const res = await fetch(`${API_BASE_URL}${endpoint}`, {
    headers: {
      "Authorization": `Bearer ${token}`,
      "Content-Type": "application/json"
    }
  });

  if (!res.ok) {
    throw new Error(`EOC data link failure: ${res.statusText}`);
  }
  return res.json();
};

export default function SituationRoom({ token }: SituationRoomProps) {
  const [selectedCode, setSelectedCode] = useState<string>("USA");
  const [timelineIndex, setTimelineIndex] = useState<number>(30); // Defaults to latest index
  
  // Overlays visibility states
  const [showVaxIntel, setShowVaxIntel] = useState<boolean>(false);
  const [showHcIntel, setShowHcIntel] = useState<boolean>(false);
  const [showAdvisor, setShowAdvisor] = useState<boolean>(false);

  // --- REACT QUERY LIVE SYNCHRONIZATION ---

  // 1. Fetch EOC registered countries
  const { 
    data: countriesData, 
    isLoading: isLoadingCountries, 
    isError: isErrorCountries, 
    refetch: refetchCountries 
  } = useQuery({
    queryKey: ["countries"],
    queryFn: () => fetchEOCData("/api/countries", token)
  });

  // 2. Fetch live pandemic outbreaks highlights for map
  const { 
    data: outbreaksData, 
    isLoading: isLoadingOutbreaks, 
    isError: isErrorOutbreaks,
    refetch: refetchOutbreaks
  } = useQuery({
    queryKey: ["outbreaks", "live"],
    queryFn: () => fetchEOCData("/api/outbreaks/live", token)
  });

  // 3. Fetch latest risk assessment scores
  const { 
    data: riskScoresData, 
    isLoading: isLoadingRisk, 
    isError: isErrorRisk,
    refetch: refetchRisk
  } = useQuery({
    queryKey: ["risk-scores"],
    queryFn: () => fetchEOCData("/api/risk-scores", token)
  });

  // 4. Fetch EOC active alerts
  const { 
    data: alertsData, 
    isLoading: isLoadingAlerts, 
    isError: isErrorAlerts,
    refetch: refetchAlerts
  } = useQuery({
    queryKey: ["alerts"],
    queryFn: () => fetchEOCData("/api/alerts", token)
  });

  // 5. Fetch pandemic metrics history for selected country
  const { 
    data: pandemicHistory, 
    isLoading: isLoadingPandemicHistory, 
    isError: isErrorPandemicHistory,
    refetch: refetchPandemicHistory
  } = useQuery({
    queryKey: ["pandemic-history", selectedCode],
    queryFn: () => fetchEOCData(`/api/pandemic/country/${selectedCode}`, token),
    enabled: !!selectedCode
  });

  // 6. Fetch vaccine metrics history for selected country
  const { 
    data: vaccineHistory, 
    isLoading: isLoadingVaccineHistory, 
    isError: isErrorVaccineHistory,
    refetch: refetchVaccineHistory
  } = useQuery({
    queryKey: ["vaccine-history", selectedCode],
    queryFn: () => fetchEOCData(`/api/vaccines/country/${selectedCode}`, token),
    enabled: !!selectedCode
  });

  // 7. Fetch healthcare capacity history for selected country
  const { 
    data: healthcareHistory, 
    isLoading: isLoadingHealthcareHistory, 
    isError: isErrorHealthcareHistory,
    refetch: refetchHealthcareHistory
  } = useQuery({
    queryKey: ["healthcare-history", selectedCode],
    queryFn: () => fetchEOCData(`/api/healthcare/country/${selectedCode}`, token),
    enabled: !!selectedCode
  });

  // 8. Fetch AI forecasts for selected country
  const { 
    data: forecastsData, 
    isLoading: isLoadingForecasts, 
    isError: isErrorForecasts,
    refetch: refetchForecasts
  } = useQuery({
    queryKey: ["forecasts", selectedCode],
    queryFn: () => fetchEOCData(`/api/forecast/country/${selectedCode}`, token),
    enabled: !!selectedCode
  });

  // Sync timeline index automatically when the history list arrives
  useEffect(() => {
    if (pandemicHistory && pandemicHistory.length > 0) {
      setTimelineIndex(pandemicHistory.length - 1);
    }
  }, [pandemicHistory]);

  // Loading and Error consolidated states
  const isLoading = 
    isLoadingCountries || 
    isLoadingOutbreaks || 
    isLoadingRisk || 
    isLoadingAlerts || 
    isLoadingPandemicHistory || 
    isLoadingVaccineHistory || 
    isLoadingHealthcareHistory || 
    isLoadingForecasts;

  const isError = 
    isErrorCountries || 
    isErrorOutbreaks || 
    isErrorRisk || 
    isErrorAlerts || 
    isErrorPandemicHistory || 
    isErrorVaccineHistory || 
    isErrorHealthcareHistory || 
    isErrorForecasts;

  const handleManualRetry = () => {
    refetchCountries();
    refetchOutbreaks();
    refetchRisk();
    refetchAlerts();
    refetchPandemicHistory();
    refetchVaccineHistory();
    refetchHealthcareHistory();
    refetchForecasts();
  };

  // Render tactical glassmorphic loading screen
  if (isLoading) {
    return (
      <div className="relative w-screen h-screen overflow-hidden bg-[#09090b] flex flex-col items-center justify-center font-mono">
        <div className="tactical-scanlines" />
        <div className="absolute inset-0 bg-radial-gradient from-cyan-950/20 via-transparent to-transparent opacity-60" />
        <div className="glass-panel p-8 rounded-lg flex flex-col items-center gap-6 max-w-md text-center shadow-2xl relative z-10 border border-cyber-500/30">
          <div className="w-16 h-16 rounded-full border-4 border-t-cyber-500 border-r-cyber-500/20 border-b-cyber-500/20 border-l-cyber-500/20 animate-spin flex items-center justify-center">
            <span className="text-[10px] text-cyber-400 animate-pulse font-bold">EOC</span>
          </div>
          <div className="flex flex-col gap-2">
            <h2 className="text-xs tracking-widest text-zinc-300 font-bold animate-pulse uppercase">
              [EOC_COMMAND_CHANNEL_CONNECTING]
            </h2>
            <p className="text-[9px] text-zinc-500 leading-relaxed uppercase">
              Establishing dynamic link and downloading epidemiological matrices over secured gateway...
            </p>
          </div>
          <div className="w-48 h-1.5 bg-zinc-950 border border-zinc-900 rounded overflow-hidden relative">
            <div className="h-full bg-cyber-500 shadow-[0_0_8px_#06b6d4] absolute left-0 top-0 w-1/3 animate-pulse" style={{ animationDuration: "1.5s" }} />
          </div>
        </div>
      </div>
    );
  }

  // Render tactical red alarm offline connection screen
  if (isError) {
    return (
      <div className="relative w-screen h-screen overflow-hidden bg-[#09090b] flex flex-col items-center justify-center font-mono">
        <div className="tactical-scanlines" />
        <div className="glass-panel p-8 rounded-lg flex flex-col items-center gap-6 max-w-md text-center shadow-2xl relative z-10 border border-emergency-red/40 bg-emergency-red/5">
          <div className="w-12 h-12 rounded-full border-2 border-emergency-red flex items-center justify-center animate-pulse">
            <span className="text-lg text-emergency-red font-bold font-mono">!</span>
          </div>
          <div className="flex flex-col gap-2">
            <h2 className="text-xs tracking-widest text-emergency-red font-bold uppercase">
              [EOC_LINK_ERROR: DISCONNECTED]
            </h2>
            <p className="text-[9px] text-zinc-400 leading-relaxed uppercase">
              Connection to primary telemetry server refused. Verify that the database is initialized and server processes are active on the host machine.
            </p>
          </div>
          <button
            onClick={handleManualRetry}
            className="px-4 py-2 bg-emergency-red/20 border border-emergency-red/50 text-emergency-red text-[9px] font-bold uppercase tracking-wider rounded hover:bg-emergency-red/30 transition-all active:scale-95 cursor-pointer"
          >
            Re-establish EOC Data Link
          </button>
        </div>
      </div>
    );
  }

  // --- TELEMETRY CALCULATIONS & NORMALIZATION ---

  // Dynamic EOC dates scrubber mapping
  const timelineDates = pandemicHistory && pandemicHistory.length > 0 
    ? pandemicHistory.map((p: any) => p.date) 
    : FALLBACK_DATES;

  const activeIndex = Math.min(timelineIndex, timelineDates.length - 1);

  // Synchronized active metrics for overlays
  const activeCountryName = countriesData?.find((c: any) => c.code === selectedCode)?.name || "United States";
  
  const latestVax = vaccineHistory && vaccineHistory[activeIndex] ? vaccineHistory[activeIndex] : null;
  const latestVaxPct = latestVax ? latestVax.population_vaccinated_pct : 0.0;
  
  const latestHc = healthcareHistory && healthcareHistory[activeIndex] ? healthcareHistory[activeIndex] : null;
  const latestStressIndex = latestHc ? latestHc.hospital_stress_index : 0.0;

  const projectedHerdImmunityDays = latestVax && latestVax.projected_herd_immunity_date 
    ? Math.max(0, Math.ceil((new Date(latestVax.projected_herd_immunity_date).getTime() - new Date(latestVax.date).getTime()) / (1000 * 60 * 60 * 24)))
    : null;

  // 1. Gather historical data timeline for charts
  const getHistoricalChartData = (): HistoricalDataPoint[] => {
    if (!pandemicHistory || !vaccineHistory || !healthcareHistory) return [];
    
    const data: HistoricalDataPoint[] = [];
    const maxIdx = Math.min(activeIndex, pandemicHistory.length - 1);
    
    for (let i = 0; i <= maxIdx; i++) {
      const p = pandemicHistory[i];
      const v = vaccineHistory[i] || { population_vaccinated_pct: 0.0 };
      const h = healthcareHistory[i] || { occupied_icu_beds: 0, hospital_stress_index: 0.0 };
      
      data.push({
        date: p.date,
        cases: p.active_cases,
        deaths: p.cumulative_deaths,
        vaccinationPct: v.population_vaccinated_pct,
        icuOccupancy: h.occupied_icu_beds,
        hospitalStress: h.hospital_stress_index
      });
    }
    return data;
  };

  // 2. Gather country threat level classifications for world map shading
  const getCountriesThreatLevels = (): Record<string, string> => {
    const levels: Record<string, string> = {};
    if (riskScoresData) {
      riskScoresData.forEach((r: any) => {
        const risk = r.overall_risk_score;
        if (risk > 75) levels[r.country_code] = "CRITICAL";
        else if (risk > 45) levels[r.country_code] = "HIGH";
        else if (risk > 25) levels[r.country_code] = "ELEVATED";
        else levels[r.country_code] = "LOW";
      });
    }
    return levels;
  };

  // 3. Gather active case loads for map hotspot circles sizing
  const getCountriesActiveCases = (): Record<string, number> => {
    const cases: Record<string, number> = {};
    if (outbreaksData) {
      outbreaksData.forEach((o: any) => {
        cases[o.country_code] = o.active_cases;
      });
    }
    return cases;
  };

  // 4. Calculate global composite threat average
  const calculateGlobalThreatIndex = (): number => {
    if (!riskScoresData || riskScoresData.length === 0) return 0.0;
    let total = 0;
    riskScoresData.forEach((r: any) => {
      total += r.overall_risk_score;
    });
    return total / riskScoresData.length;
  };

  const globalThreatIndex = calculateGlobalThreatIndex();
  
  // 5. Count of highly stressed active sectors
  const activeHotspotsCount = riskScoresData 
    ? riskScoresData.filter((r: any) => r.overall_risk_score > 45).length 
    : 0;

  // 6. Map snake_case database alerts into camelCase React props format
  const mappedAlerts: SystemAlert[] = alertsData 
    ? alertsData.map((al: any) => ({
        id: al.id,
        countryCode: al.country_code,
        countryName: al.country_name,
        type: al.type,
        severity: al.severity,
        title: al.title,
        message: al.message,
        timestamp: al.timestamp,
        isResolved: al.is_resolved
      })) 
    : [];

  const criticalAlertStrings = mappedAlerts.map(
    al => `${al.countryName ? `[${al.countryName.toUpperCase()}] ` : ""}${al.title}`
  );

  // 7. Divide AI forecasts by model types
  const lstmPredictions: ModelPrediction[] = forecastsData 
    ? forecastsData
        .filter((f: any) => f.model_name === "LSTM-Neural")
        .map((f: any) => ({
          horizon: Math.ceil((new Date(f.target_date).getTime() - new Date(f.forecast_date).getTime()) / (1000 * 60 * 60 * 24)),
          targetDate: f.target_date,
          predictedCases: f.predicted_cases,
          confidenceLower: f.confidence_lower,
          confidenceUpper: f.confidence_upper,
          explanation: f.trend_explanation
        })) 
    : [];

  const prophetPredictions: ModelPrediction[] = forecastsData 
    ? forecastsData
        .filter((f: any) => f.model_name === "Prophet-Ensemble")
        .map((f: any) => ({
          horizon: Math.ceil((new Date(f.target_date).getTime() - new Date(f.forecast_date).getTime()) / (1000 * 60 * 60 * 24)),
          targetDate: f.target_date,
          predictedCases: f.predicted_cases,
          confidenceLower: f.confidence_lower,
          confidenceUpper: f.confidence_upper,
          explanation: f.trend_explanation
        })) 
    : [];

  const handleCountrySelection = (code: string) => {
    setSelectedCode(code);
  };

  return (
    <div className="relative w-screen h-screen overflow-hidden bg-[#09090b]">
      {/* 1. TOP Threat Banner Control Deck */}
      <ThreatBanner
        selectedCountryName={activeCountryName}
        selectedCountryCode={selectedCode}
        globalThreatIndex={globalThreatIndex}
        activeHotspotsCount={activeHotspotsCount}
        criticalAlerts={criticalAlertStrings}
        showVaxIntel={showVaxIntel}
        onVaxIntelToggle={() => setShowVaxIntel(!showVaxIntel)}
        showHcIntel={showHcIntel}
        onHcIntelToggle={() => setShowHcIntel(!showHcIntel)}
        showAdvisor={showAdvisor}
        onAdvisorToggle={() => setShowAdvisor(!showAdvisor)}
      />

      {/* 2. CENTER Vector projection World Map */}
      <WorldMap
        selectedCountryCode={selectedCode}
        onCountrySelect={handleCountrySelection}
        countryThreatLevels={getCountriesThreatLevels()}
        countryActiveCases={getCountriesActiveCases()}
      />

      {/* 3. LEFT Floating Outbreak Feed */}
      <OutbreakFeed
        alerts={mappedAlerts}
        onAlertClick={handleCountrySelection}
      />

      {/* 4. RIGHT Floating AI Forecast Engine */}
      <ForecastPanel
        countryName={activeCountryName}
        countryCode={selectedCode}
        historicalData={getHistoricalChartData()}
        lstmPredictions={lstmPredictions}
        prophetPredictions={prophetPredictions}
        latestVaxPct={latestVaxPct}
        latestStressIndex={latestStressIndex}
        projectedHerdImmunityDays={latestVaxPct >= 80 ? null : projectedHerdImmunityDays}
      />

      {/* 4.5 VACCINE INTELLIGENCE OVERLAY */}
      {showVaxIntel && (
        <VaccineIntelligence
          countryCode={selectedCode}
          countryName={activeCountryName}
          latestVaxPct={latestVaxPct}
          projectedHerdImmunityDays={latestVaxPct >= 80 ? null : projectedHerdImmunityDays}
          onClose={() => setShowVaxIntel(false)}
        />
      )}

      {/* 4.6 HEALTHCARE CAPACITY OVERLAY */}
      {showHcIntel && (
        <HealthcareCapacity
          countryCode={selectedCode}
          countryName={activeCountryName}
          totalIcuBeds={latestHc ? latestHc.total_icu_beds : 0}
          occupiedIcuBeds={latestHc ? latestHc.occupied_icu_beds : 0}
          ventilatorUtilizationRate={latestHc ? latestHc.ventilator_utilization_rate : 0.0}
          ppeSupplyDays={latestHc ? latestHc.ppe_supply_days : 0}
          healthcareWorkersInfected={latestHc ? latestHc.healthcare_workers_infected : 0}
          hospitalStressIndex={latestStressIndex}
          onClose={() => setShowHcIntel(false)}
        />
      )}

      {/* 4.7 SECURE RAG ADVISOR OVERLAY */}
      {showAdvisor && (
        <ChatTerminal
          token={token}
          onClose={() => setShowAdvisor(false)}
        />
      )}

      {/* 5. BOTTOM Scrubber Timeline Control */}
      <TimelineControl
        dates={timelineDates}
        currentIndex={activeIndex}
        onIndexChange={(idx) => setTimelineIndex(idx)}
      />
    </div>
  );
}
