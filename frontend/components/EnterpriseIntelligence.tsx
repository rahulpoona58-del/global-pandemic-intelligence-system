"use client";

import React, { useState } from "react";
import { Search, Globe, Database, TrendingUp, Notebook, FileText, Bell, Check, Plus, Trash, Bookmark, Download } from "lucide-react";
import { Card, Badge, Button, Input, Table, StatusChip, ProgressBar, MetricCard, Panel } from "@/components/UI/DesignSystem";

// ==========================================
// MODULE 1: GLOBAL SEARCH
// ==========================================
export const GlobalSearchModule = () => {
  const [query, setQuery] = useState("");
  const [filters, setFilters] = useState({ disease: "", country: "", variant: "", source: "", date: "" });
  
  const mockResults = [
    { id: 1, disease: "Nipah Virus", country: "India", variant: "NiV-Kerala", source: "WHO EOC", date: "2026-05-28", status: "CONFIRMED" },
    { id: 2, disease: "Yellow Fever", country: "Nigeria", variant: "YFV-Oyo", source: "NCDC", date: "2026-05-29", status: "LIKELY_TRUE" },
    { id: 3, disease: "H5N1 Influenza", country: "United States", variant: "H5N1-Clade2.3", source: "CDC Atlanta", date: "2026-05-30", status: "CONFIRMED" },
  ];

  const filteredResults = mockResults.filter(r => {
    const matchesQuery = r.disease.toLowerCase().includes(query.toLowerCase()) || 
                         r.country.toLowerCase().includes(query.toLowerCase()) ||
                         r.variant.toLowerCase().includes(query.toLowerCase());
    const matchesDisease = !filters.disease || r.disease.toLowerCase().includes(filters.disease.toLowerCase());
    const matchesCountry = !filters.country || r.country.toLowerCase().includes(filters.country.toLowerCase());
    return matchesQuery && matchesDisease && matchesCountry;
  });

  return (
    <Panel title="EOC Global Intelligence Search" subtitle="Surveillance index search cross-matching filters">
      <div className="flex flex-col gap-4">
        <div className="flex gap-3">
          <Input 
            placeholder="Search by pathogen, territory, or variant lineage..." 
            value={query} 
            onChange={(e) => setQuery(e.target.value)} 
          />
          <Button variant="primary" className="shrink-0 h-10 px-5">Query Registry</Button>
        </div>
        
        <div className="grid grid-cols-3 gap-3 text-xs bg-slate-50 p-3 rounded-md border border-slate-200/50">
          <Input 
            label="Filter Pathogen" 
            placeholder="e.g. Nipah" 
            value={filters.disease} 
            onChange={(e) => setFilters({...filters, disease: e.target.value})} 
          />
          <Input 
            label="Filter Country" 
            placeholder="e.g. India" 
            value={filters.country} 
            onChange={(e) => setFilters({...filters, country: e.target.value})} 
          />
          <Input 
            label="Filter Source" 
            placeholder="e.g. WHO" 
            value={filters.source} 
            onChange={(e) => setFilters({...filters, source: e.target.value})} 
          />
        </div>

        <Table headers={["Pathogen", "Territory", "Lineage", "Reporting Node", "Audit Date", "Verification"]}>
          {filteredResults.map((r) => (
            <tr key={r.id} className="hover:bg-slate-50">
              <td className="px-4 py-2.5 font-bold text-slate-800">{r.disease}</td>
              <td className="px-4 py-2.5 font-semibold text-slate-600">{r.country}</td>
              <td className="px-4 py-2.5 font-mono text-slate-500">{r.variant}</td>
              <td className="px-4 py-2.5 text-slate-500">{r.source}</td>
              <td className="px-4 py-2.5 font-mono text-[10px] text-slate-400">{r.date}</td>
              <td className="px-4 py-2.5"><StatusChip status={r.status as any} /></td>
            </tr>
          ))}
        </Table>
      </div>
    </Panel>
  );
};

// ==========================================
// MODULE 2: COUNTRY INTELLIGENCE
// ==========================================
export const CountryIntelligenceModule = () => {
  const [selectedCountry, setSelectedCountry] = useState("BRA");
  
  const mockCountryData: Record<string, any> = {
    BRA: { name: "Brazil", risk: 84.3, vax: 71.4, beds: "42,000/45,000", variants: "Gamma-Amazonas, Zika", advisory: "Level 3: Outbreak Warning" },
    USA: { name: "United States", risk: 32.5, vax: 79.8, beds: "98,000/120,000", variants: "H5N1 Clade 2.3", advisory: "Level 1: Monitor Outbreaks" },
    ZAF: { name: "South Africa", risk: 54.1, vax: 40.0, beds: "12,000/18,000", variants: "Omicron-Tactical", advisory: "Level 2: Travel Advisory" }
  };

  const active = mockCountryData[selectedCountry] || mockCountryData.BRA;

  return (
    <Panel title="EOC Country Intelligence Briefings" subtitle="National healthcare loading, vaccine levels, and variant indices">
      <div className="flex flex-col gap-4">
        <div className="flex gap-2">
          {Object.keys(mockCountryData).map((code) => (
            <Button 
              key={code} 
              variant={selectedCountry === code ? "primary" : "secondary"} 
              size="sm" 
              onClick={() => setSelectedCountry(code)}
            >
              {mockCountryData[code].name} ({code})
            </Button>
          ))}
        </div>

        <div className="grid grid-cols-2 gap-4">
          <MetricCard label="AI Outbreak Risk Index" value={`${active.risk.toFixed(1)}/100`} subtext="Composite Risk" />
          <MetricCard label="Immunization Level" value={`${active.vax.toFixed(1)}%`} subtext="Herd Barrier Target: 80%" />
        </div>

        <div className="flex flex-col gap-2 bg-slate-50 border border-slate-200/50 p-4 rounded-lg text-xs text-slate-700">
          <div className="grid grid-cols-2 gap-y-3">
            <div>
              <strong className="text-slate-400 block uppercase text-[9px] tracking-wider font-mono">ICU Bed Occupancy</strong>
              <span className="font-semibold text-slate-800">{active.beds}</span>
            </div>
            <div>
              <strong className="text-slate-400 block uppercase text-[9px] tracking-wider font-mono">Dominant Pathogen Mutants</strong>
              <span className="font-semibold text-slate-800">{active.variants}</span>
            </div>
            <div className="col-span-2">
              <strong className="text-slate-400 block uppercase text-[9px] tracking-wider font-mono">Government Travel Advisories</strong>
              <span className="font-semibold text-slate-800">{active.advisory}</span>
            </div>
          </div>
        </div>
      </div>
    </Panel>
  );
};

// ==========================================
// MODULE 3: DISEASE PROFILES
// ==========================================
export const DiseaseProfilesModule = () => {
  const [selectedDisease, setSelectedDisease] = useState("Nipah");

  const mockDiseaseData: Record<string, any> = {
    Nipah: { transmission: "Zoonotic (Bat vector, direct contact)", symptoms: "Encephalitis, fever, respiratory stress", mortality: "40% - 75%", guidance: "Strict isolation protocols, droplet precautions, secure burial rituals." },
    Influenza: { transmission: "Aerosol droplets, contact surfaces", symptoms: "Fever, muscle aches, sore throat, fatigue", mortality: "0.1% - 1.0%", guidance: "Annual booster administration, mask usage in crowded sectors, isolation of positive nodes." },
    YellowFever: { transmission: "Mosquito vector (Aedes aegypti)", symptoms: "Acute fever, jaundice, hemorrhagic state", mortality: "15% - 50%", guidance: "Vector eradication programs, mandatory yellow book vaccination for travel nodes." }
  };

  const active = mockDiseaseData[selectedDisease] || mockDiseaseData.Nipah;

  return (
    <Panel title="WHO Global Disease Reference Manual" subtitle="Clinical transmission vectors, diagnostic symptoms, and isolation guidance">
      <div className="flex flex-col gap-4">
        <div className="flex gap-2">
          {Object.keys(mockDiseaseData).map((name) => (
            <Button 
              key={name} 
              variant={selectedDisease === name ? "primary" : "secondary"} 
              size="sm" 
              onClick={() => setSelectedDisease(name)}
            >
              {name}
            </Button>
          ))}
        </div>

        <div className="flex flex-col gap-3 bg-slate-50 border border-slate-200/50 p-4 rounded-lg text-xs text-slate-700 leading-relaxed">
          <div>
            <strong className="text-slate-400 block uppercase text-[9px] tracking-wider font-mono">Transmission Vectors</strong>
            <span className="font-semibold text-slate-800">{active.transmission}</span>
          </div>
          <div>
            <strong className="text-slate-400 block uppercase text-[9px] tracking-wider font-mono">Primary Diagnostic Symptoms</strong>
            <span className="font-semibold text-slate-800">{active.symptoms}</span>
          </div>
          <div>
            <strong className="text-slate-400 block uppercase text-[9px] tracking-wider font-mono">Estimated Case Fatality Rate</strong>
            <span className="font-semibold text-eoc-red font-bold">{active.mortality}</span>
          </div>
          <div className="border-t border-slate-200/60 pt-3 mt-1">
            <strong className="text-[#0F4C81] block uppercase text-[9px] tracking-wider font-mono">Official WHO Operational Directives</strong>
            <span className="font-semibold text-slate-800">{active.guidance}</span>
          </div>
        </div>
      </div>
    </Panel>
  );
};

// ==========================================
// MODULE 4: ADVANCED ANALYTICS
// ==========================================
export const AdvancedAnalyticsModule = () => {
  const regionalRates = [
    { region: "Americas (AMRO)", riskAvg: 42.5, activeOutbreaks: 8, vaxAvg: 76.2 },
    { region: "South-East Asia (SEARO)", riskAvg: 58.1, activeOutbreaks: 12, vaxAvg: 68.4 },
    { region: "Africa (AFRO)", riskAvg: 64.2, activeOutbreaks: 19, vaxAvg: 41.5 },
    { region: "Europe (EURO)", riskAvg: 22.4, activeOutbreaks: 3, vaxAvg: 80.1 },
  ];

  return (
    <Panel title="Regional Comparative Analytics" subtitle="Cross-regional risk indices and active transmission vectors">
      <div className="flex flex-col gap-3">
        <Table headers={["WHO Office Region", "Risk Average", "Active Outbreaks", "Vax Average"]}>
          {regionalRates.map((r, idx) => (
            <tr key={idx} className="hover:bg-slate-50">
              <td className="px-4 py-2.5 font-bold text-slate-800">{r.region}</td>
              <td className="px-4 py-2.5 text-slate-700 font-semibold">{r.riskAvg.toFixed(1)}/100</td>
              <td className="px-4 py-2.5 font-mono text-eoc-red font-bold">{r.activeOutbreaks} zones</td>
              <td className="px-4 py-2.5 text-eoc-green font-bold">{r.vaxAvg.toFixed(1)}%</td>
            </tr>
          ))}
        </Table>
      </div>
    </Panel>
  );
};

// ==========================================
// MODULE 5: ANALYST WORKSPACE
// ==========================================
export const AnalystWorkspaceModule = () => {
  const [bookmarks, setBookmarks] = useState<string[]>(["Nipah Kerala 2026", "Brazil ICU Capacity"]);
  const [newBookmark, setNewBookmark] = useState("");
  const [notes, setNotes] = useState("Investigating case growth differentials between Oyo and Geneva...");

  const handleAddBookmark = (e: React.FormEvent) => {
    e.preventDefault();
    if (!newBookmark.trim()) return;
    setBookmarks([...bookmarks, newBookmark]);
    setNewBookmark("");
  };

  const handleRemoveBookmark = (item: string) => {
    setBookmarks(bookmarks.filter(b => b !== item));
  };

  return (
    <Panel title="EOC Analyst Workspace Notebook" subtitle="Local operational session bookmarks, tracking lists, and scratch notes">
      <div className="grid grid-cols-2 gap-6">
        
        {/* Bookmarks */}
        <div className="flex flex-col gap-3 border-r border-slate-100 pr-6">
          <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider font-mono flex items-center gap-1.5">
            <Bookmark className="w-3.5 h-3.5 text-[#0F4C81]" /> Saved Outbreak Investigations
          </span>
          
          <form onSubmit={handleAddBookmark} className="flex gap-2">
            <input 
              type="text" 
              placeholder="Investigation label..." 
              value={newBookmark}
              onChange={(e) => setNewBookmark(e.target.value)}
              className="flex-1 border border-slate-200 rounded px-2.5 py-1 text-xs text-slate-700 bg-white"
            />
            <Button type="submit" variant="primary" size="sm" className="h-8">Add</Button>
          </form>

          <div className="flex flex-col gap-1.5 mt-2">
            {bookmarks.map((b, idx) => (
              <div key={idx} className="bg-slate-50 border border-slate-200/50 rounded p-2 flex justify-between items-center text-xs font-semibold text-slate-700">
                <span>{b}</span>
                <button onClick={() => handleRemoveBookmark(b)} className="text-slate-400 hover:text-eoc-red">
                  <Trash className="w-3.5 h-3.5" />
                </button>
              </div>
            ))}
          </div>
        </div>

        {/* Notes */}
        <div className="flex flex-col gap-3">
          <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider font-mono flex items-center gap-1.5">
            <Notebook className="w-3.5 h-3.5 text-[#0F4C81]" /> Analyst Scratch Notepad
          </span>
          <textarea 
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            className="w-full h-32 border border-slate-200 rounded-md p-3 text-xs text-slate-700 bg-white placeholder-slate-400 focus:outline-none focus:border-[#0F4C81] focus:ring-1 focus:ring-[#0F4C81] transition-all font-mono resize-none"
            placeholder="Type clinical notes or active session comments here..."
          />
        </div>

      </div>
    </Panel>
  );
};

// ==========================================
// MODULE 6: EXECUTIVE REPORTS
// ==========================================
export const ExecutiveReportsModule = () => {
  const [downloading, setDownloading] = useState<string | null>(null);

  const handleTriggerDownload = (format: "PDF" | "Excel") => {
    setDownloading(format);
    setTimeout(() => {
      setDownloading(null);
      alert(`Executive EOC report compiled in ${format} format successfully.`);
    }, 1000);
  };

  return (
    <Panel title="EOC Executive Briefings Builder" subtitle="Generate regulatory clinical summaries and weekly reports formats">
      <div className="flex gap-4">
        <Button 
          variant="secondary" 
          disabled={downloading !== null}
          onClick={() => handleTriggerDownload("PDF")}
          className="flex-1 h-12 flex items-center justify-center gap-2 border border-slate-200 hover:bg-slate-50"
        >
          <FileText className="w-4.5 h-4.5 text-eoc-red" />
          <span>{downloading === "PDF" ? "Compiling PDF..." : "Generate PDF Briefing"}</span>
        </Button>

        <Button 
          variant="secondary" 
          disabled={downloading !== null}
          onClick={() => handleTriggerDownload("Excel")}
          className="flex-1 h-12 flex items-center justify-center gap-2 border border-slate-200 hover:bg-slate-50"
        >
          <Download className="w-4.5 h-4.5 text-eoc-green" />
          <span>{downloading === "Excel" ? "Formatting Excel..." : "Generate Excel Datasets"}</span>
        </Button>
      </div>
    </Panel>
  );
};

// ==========================================
// MODULE 7: GLOBAL ALERTS
// ==========================================
export const GlobalAlertsModule = () => {
  const [alerts, setAlerts] = useState([
    { id: 1, text: "H5N1 bird flu transmission vector detected in Colorado dairy cattle.", severity: "HIGH", active: true },
    { id: 2, text: "Yellow fever outbreak containment loops completed in Oyo State territory.", severity: "MEDIUM", active: false }
  ]);

  const handleDismissAlert = (id: number) => {
    setAlerts(alerts.map(a => a.id === id ? { ...a, active: false } : a));
  };

  return (
    <Panel title="EOC Notification Center" subtitle="Direct alerts from WHO surveillance operations">
      <div className="flex flex-col gap-3">
        <div className="flex flex-col gap-2">
          {alerts.filter(a => a.active).map(a => (
            <div key={a.id} className="bg-red-50 border border-red-200/50 rounded-lg p-3 flex gap-3 items-start relative">
              <Bell className="w-4 h-4 text-eoc-red shrink-0 mt-0.5 animate-bounce" />
              <div className="flex-1 flex flex-col gap-0.5">
                <span className="text-[10px] font-bold text-eoc-red uppercase tracking-wider font-mono">{a.severity} Outbreak Threat Alert</span>
                <p className="text-xs text-slate-700 font-semibold pr-6 leading-normal">{a.text}</p>
              </div>
              <button onClick={() => handleDismissAlert(a.id)} className="absolute right-3 top-3 text-slate-400 hover:text-slate-600">
                &times;
              </button>
            </div>
          ))}
          {alerts.filter(a => a.active).length === 0 && (
            <div className="text-center py-6 text-slate-400 text-xs font-semibold uppercase tracking-wider">
              No active critical notifications.
            </div>
          )}
        </div>
      </div>
    </Panel>
  );
};
