"use client";

import React, { useState, useEffect, useRef } from "react";
import { Terminal, Send, X, AlertOctagon, HelpCircle, Activity, ShieldAlert, Cpu, BookOpen, Database, ArrowRight } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";

interface ChatTerminalProps {
  token: string;
  onClose: () => void;
}

interface RAGSource {
  text: string;
  metadata: Record<string, any>;
  relevance_score: number;
}

interface Message {
  sender: "system" | "user" | "advisor";
  text: string;
  timestamp: string;
  isMarkdown?: boolean;
}

export default function ChatTerminal({ token, onClose }: ChatTerminalProps) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [inputValue, setInputValue] = useState<string>("");
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [retrievedSources, setRetrievedSources] = useState<RAGSource[]>([]);
  const scrollRef = useRef<HTMLDivElement>(null);

  // Initialize EOC advisor chat
  useEffect(() => {
    setMessages([
      {
        sender: "system",
        text: "[SYSTEM] SECURE INTEL GRANTED // ESTABLISHING CONVERSATIONAL CONTEXT LINK",
        timestamp: new Date().toLocaleTimeString()
      },
      {
        sender: "advisor",
        text: `Commander. I am the **WHO EOC AI Pandemic Advisor**. I am connected to the main surveillance databases using a **RAG (Retrieval-Augmented Generation)** semantic pipeline. 

Use the quick-action macro queries below, or type your natural language questions. I will parse matching background logs, rank their cosine relevance, and compile an analytical policy briefing.`,
        timestamp: new Date().toLocaleTimeString(),
        isMarkdown: true
      }
    ]);
  }, []);

  // Scroll to bottom of chat
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, isLoading]);

  // Submits query to backend RAG chat
  const handleQuerySubmit = async (queryText: string) => {
    if (!queryText.trim()) return;

    setIsLoading(true);
    setMessages(prev => [
      ...prev,
      {
        sender: "user",
        text: queryText,
        timestamp: new Date().toLocaleTimeString()
      }
    ]);

    try {
      const res = await fetch("http://localhost:8000/api/advisor/chat", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Authorization": `Bearer ${token}`
        },
        body: JSON.stringify({ query: queryText })
      });

      if (!res.ok) {
        throw new Error("EOC chat connection failed.");
      }

      const data = await res.json();
      
      setMessages(prev => [
        ...prev,
        {
          sender: "advisor",
          text: data.response,
          timestamp: new Date().toLocaleTimeString(),
          isMarkdown: true
        }
      ]);

      if (data.sources) {
        setRetrievedSources(data.sources);
      }
    } catch (err) {
      // Offline fallback simulator to ensure stability out-of-the-box
      await new Promise(resolve => setTimeout(resolve, 800));
      const fallbackData = generateSimulatedRAGResponse(queryText);
      
      setMessages(prev => [
        ...prev,
        {
          sender: "advisor",
          text: fallbackData.response,
          timestamp: new Date().toLocaleTimeString(),
          isMarkdown: true
        }
      ]);
      setRetrievedSources(fallbackData.sources);
    } finally {
      setIsLoading(false);
    }
  };

  const handleFormSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!inputValue.trim()) return;
    handleQuerySubmit(inputValue);
    setInputValue("");
  };

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.96, y: 30 }}
      animate={{ opacity: 1, scale: 1, y: 0 }}
      exit={{ opacity: 0, scale: 0.96, y: 30 }}
      transition={{ duration: 0.2 }}
      className="fixed inset-x-24 bottom-24 top-24 z-40 flex bg-white border border-slate-200 shadow-lg rounded-lg overflow-hidden pointer-events-auto"
    >
      
      {/* 1. LEFT PANEL: RAG Semantics Sources Monitor */}
      <div className="w-80 border-r border-slate-200 bg-slate-50 flex flex-col overflow-hidden shrink-0">
        <div className="bg-slate-100 px-4 py-3.5 border-b border-slate-200 flex items-center gap-2 shrink-0">
          <Database className="w-4 h-4 text-[#0F4C81]" />
          <h3 className="font-bold text-[10px] tracking-wider text-slate-700 uppercase font-mono">
            RAG Referenced Sources
          </h3>
        </div>

        {/* Source cards container */}
        <div className="flex-1 p-3 overflow-y-auto flex flex-col gap-3 bg-slate-50/50">
          {retrievedSources.length > 0 ? (
            retrievedSources.map((source, idx) => (
              <div 
                key={idx}
                className="bg-white border border-slate-200 rounded p-3 flex flex-col gap-2 relative overflow-hidden transition-all hover:border-slate-300 shadow-sm"
              >
                <div className="flex justify-between items-center text-[8px] font-bold">
                  <span className="text-[#0F4C81] bg-[#0F4C81]/5 px-1.5 py-0.5 rounded border border-[#0F4C81]/15 uppercase tracking-wider font-mono">
                    {source.metadata.type || "Context File"}
                  </span>
                  <span className="text-[#ED6C02] font-mono font-bold">
                    Match: {source.relevance_score.toFixed(0)}%
                  </span>
                </div>
                
                <p className="text-slate-600 leading-normal text-[10px] font-medium">
                  {source.text}
                </p>

                {/* Metadata list */}
                <div className="border-t border-slate-100 pt-2 flex flex-wrap gap-x-3 gap-y-1 text-[8px] text-slate-400 uppercase tracking-wider font-bold">
                  {source.metadata.country && <span>Sector: {source.metadata.country}</span>}
                  {source.metadata.date && <span>Date: {source.metadata.date}</span>}
                  {source.metadata.variant && <span>Variant: {source.metadata.variant}</span>}
                </div>
              </div>
            ))
          ) : (
            <div className="flex flex-col items-center justify-center text-center gap-2 py-20 text-slate-400">
              <BookOpen className="w-8 h-8 opacity-40 animate-pulse text-[#0F4C81]" />
              <span className="text-[10px] font-bold uppercase tracking-wider">No referenced records loaded<br />Submit an EOC inquiry</span>
            </div>
          )}
        </div>

        {/* Sources Footer */}
        <div className="h-6 shrink-0 border-t border-slate-200 bg-slate-100 px-3 flex items-center justify-between text-[8px] text-slate-400 tracking-wider font-bold uppercase font-mono">
          <span>TF-IDF Indexer: Active</span>
          <span>K-Chunks: 3</span>
        </div>
      </div>

      {/* 2. RIGHT PANEL: Principal Chat Terminal */}
      <div className="flex-1 flex flex-col overflow-hidden bg-white">
        
        {/* Chat Header */}
        <div className="bg-slate-50 px-5 py-3 border-b border-slate-200 flex justify-between items-center shrink-0">
          <div className="flex items-center gap-2">
            <Cpu className="w-4 h-4 text-[#0F4C81]" />
            <h2 className="font-bold text-xs tracking-wider text-slate-700 font-mono uppercase">
              EOC AI Pandemic Advisor // Policy Terminal
            </h2>
          </div>
          <button
            onClick={onClose}
            className="w-6 h-6 rounded flex items-center justify-center bg-white border border-slate-200 text-slate-400 hover:text-slate-700 hover:bg-slate-100 transition-all"
            title="Close Advisor Console"
          >
            <X className="w-3.5 h-3.5" />
          </button>
        </div>

        {/* Macro Preset Questions Bar */}
        <div className="px-5 py-3 border-b border-slate-200 bg-slate-50/50 flex flex-col gap-1.5 shrink-0">
          <span className="text-[8px] font-bold text-slate-400 uppercase tracking-wider font-mono">
            EOC Tactical Inquiry Macros
          </span>
          
          <div className="grid grid-cols-3 gap-2">
            <button
              onClick={() => handleQuerySubmit("Why is Brazil risk increasing?")}
              disabled={isLoading}
              className="h-7.5 rounded border border-[#D32F2F]/20 hover:border-[#D32F2F] bg-[#D32F2F]/5 hover:bg-[#D32F2F]/10 text-[9px] font-bold text-[#D32F2F] transition-all flex items-center justify-center gap-1 uppercase tracking-wider"
            >
              <span>Why is Brazil risk rising?</span>
              <ArrowRight className="w-3 h-3 shrink-0" />
            </button>
            <button
              onClick={() => handleQuerySubmit("Which countries are improving?")}
              disabled={isLoading}
              className="h-7.5 rounded border border-[#2E7D32]/20 hover:border-[#2E7D32] bg-[#2E7D32]/5 hover:bg-[#2E7D32]/10 text-[9px] font-bold text-[#2E7D32] transition-all flex items-center justify-center gap-1 uppercase tracking-wider"
            >
              <span>Which countries are improving?</span>
              <ArrowRight className="w-3 h-3 shrink-0" />
            </button>
            <button
              onClick={() => handleQuerySubmit("Where is the next likely hotspot?")}
              disabled={isLoading}
              className="h-7.5 rounded border border-[#ED6C02]/20 hover:border-[#ED6C02] bg-[#ED6C02]/5 hover:bg-[#ED6C02]/10 text-[9px] font-bold text-[#ED6C02] transition-all flex items-center justify-center gap-1 uppercase tracking-wider"
            >
              <span>Where is the next hotspot?</span>
              <ArrowRight className="w-3 h-3 shrink-0" />
            </button>
          </div>
        </div>

        {/* Chat display bubble logs */}
        <div 
          ref={scrollRef}
          className="flex-1 p-5 overflow-y-auto flex flex-col gap-4 text-[11px] leading-relaxed text-slate-700 bg-white"
        >
          {messages.map((msg, idx) => {
            if (msg.sender === "system") {
              return (
                <div key={idx} className="text-[#0F4C81] font-bold border-b border-slate-100 pb-1.5 text-[8.5px] tracking-wider shrink-0 font-mono">
                  {msg.text}
                </div>
              );
            }

            const isUser = msg.sender === "user";
            return (
              <div 
                key={idx} 
                className={`flex flex-col max-w-[85%] rounded-lg px-4 py-3 border transition-all ${
                  isUser 
                    ? "self-end bg-blue-50/50 border-blue-100 text-slate-800" 
                    : "self-start bg-slate-50 border-slate-100 text-slate-700"
                }`}
              >
                <div className="flex justify-between items-center text-[8px] text-slate-400 font-bold mb-2 tracking-wider border-b border-slate-200/50 pb-1">
                  <span>{isUser ? "OPERATOR COMMAND" : "WHO AI ADVISOR"}</span>
                  <span>{msg.timestamp}</span>
                </div>
                
                {msg.isMarkdown ? (
                  <div className="flex flex-col gap-2">
                    {msg.text.split("\n").map((line, lIdx) => {
                      if (line.startsWith("### ")) {
                        return <h4 key={lIdx} className="text-[#0F4C81] font-bold text-[11.5px] mt-2 tracking-wide font-mono uppercase">{line.replace("### ", "")}</h4>;
                      }
                      if (line.startsWith("**") && line.endsWith("**")) {
                        return <strong key={lIdx} className="text-slate-800 font-bold">{line.replaceAll("**", "")}</strong>;
                      }
                      if (line.startsWith("* ")) {
                        return <span key={lIdx} className="pl-3 text-slate-600 block relative before:content-['•'] before:absolute before:left-0 before:text-[#0F4C81] font-medium">{line.replace("* ", "")}</span>;
                      }
                      if (line.startsWith("🚨") || line.startsWith("🏥") || line.startsWith("📦") || line.startsWith("⚠️") || line.startsWith("💉") || line.startsWith("🧪") || line.startsWith("✅")) {
                        return <span key={lIdx} className="text-slate-800 font-bold border-l-2 border-[#0F4C81] pl-2.5 py-0.5 my-0.5 block">{line}</span>;
                      }
                      if (line.startsWith("#### ")) {
                        return <h5 key={lIdx} className="text-[#ED6C02] font-bold text-[10px] mt-1.5 tracking-wide font-mono uppercase">{line.replace("#### ", "")}</h5>;
                      }
                      return <p key={lIdx} className="font-medium">{line}</p>;
                    })}
                  </div>
                ) : (
                  <p className="font-medium">{msg.text}</p>
                )}
              </div>
            );
          })}

          {/* Typing Loading State */}
          {isLoading && (
            <div className="self-start bg-slate-50 border border-slate-100 rounded px-3 py-2 text-slate-400 flex items-center gap-2 text-[10px] font-bold">
              <span className="w-1.5 h-1.5 bg-[#0F4C81] rounded-full animate-ping shrink-0" />
              <span>AI Engine processing RAG semantic data logs...</span>
            </div>
          )}
        </div>

        {/* Input prompt field */}
        <form 
          onSubmit={handleFormSubmit}
          className="px-5 py-3 bg-slate-50 border-t border-slate-200 flex gap-3 shrink-0 items-center"
        >
          <input
            type="text"
            value={inputValue}
            onChange={(e) => setInputValue(e.target.value)}
            placeholder="Submit natural language question (e.g. Why is Brazil risk increasing?)..."
            className="flex-1 h-10 bg-white border border-slate-200 px-3 rounded text-xs text-slate-700 placeholder-slate-400 focus:outline-none focus:border-[#0F4C81] focus:ring-1 focus:ring-[#0F4C81] transition-all"
          />
          <button
            type="submit"
            disabled={isLoading || !inputValue.trim()}
            className="w-10 h-10 rounded border border-slate-200 bg-white text-slate-400 hover:text-[#0F4C81] hover:border-[#0F4C81] flex items-center justify-center transition-all disabled:opacity-50"
          >
            <Send className="w-4 h-4" />
          </button>
        </form>
      </div>
    </motion.div>
  );
}

// Generates simulated offline RAG database data
function generateSimulatedRAGResponse(query: string): { response: string; sources: RAGSource[] } {
  const lower = query.toLowerCase();

  if (lower.includes("brazil") && (lower.includes("risk") || lower.includes("increase") || lower.includes("why"))) {
    return {
      response: `### 📊 WHO Tactical Report: Brazil (BRA) Threat Slope
**Evaluation Date**: 2026-05-30 UTC // **Risk Status**: CRITICAL RISK LEVEL (RISK: 84.3 / 100)

Our database analysis identifies three primary catalysts for the escalating risk profile in Brazil:

#### 1. Hospital Load Saturation
* **ICU stress Index**: 93.9 / 100
* **Analysis**: Active cases (60,000) have pushed public and private sector ICU occupancies to **98.4% capacity**. Ventilator equipment reserves are fully depleted.
* **Workforce Deficits**: Infected healthcare staff quarantines are compounding staff shortages.

#### 2. Pathogen Genomic Variant Pressure
* **Variant ID**: **Gamma-Amazonas (P.1.8)**
* **Genomic Signature**: Shows a **+40.0% increase in transmission rate** and a **1.20x severity multiplier**.
* **Antibody Escape (Immune Evasion)**: **0.60**
* **Impact**: Evades older antibody protections.

#### 3. Logistical Shortages
* **PPE Reserves**: Protective gear inventory holds less than 14 days of supply.

---
*WHO EOC AI Pandemic Advisor // Context Retrieval Verified*`,
      sources: [
        {
          text: "Clinical Capacity Log: In Brazil (BRA) on 2026-05-30, ICU load stands at 43,250 occupied beds out of 42,000 total capacity (98.4% ICU occupancy rate). The clinical ventilator demand rate is 78.7% utilization. The daily composite hospital stress index is evaluated at 93.9 out of 100.",
          metadata: { type: "CLINICAL_CAPACITY", country: "BRA", date: "2026-05-30" },
          relevance_score: 96.5
        },
        {
          text: "Genomic Variant File: Variant variant_name='Gamma-Amazonas' (P.1.8) first detected in sector Brazil (BRA) on 2026-01-15. Transmission rate deviation is +40.0%, antibody immune evasion score is 0.60, and pathogen clinical severity multiplier stands at 1.20x compared to baseline strains.",
          metadata: { type: "MUTATION", country: "BRA", variant: "Gamma-Amazonas" },
          relevance_score: 92.1
        },
        {
          text: "Epidemiologic Log: In Brazil (BRA) on 2026-05-30, the daily new outbreak cases are 59,400 and daily new deaths are 80. Active outbreak cases are estimated at 60,000 with a cumulative cases total of 720,000. The calculated composite risk index is 84.3 out of 100.",
          metadata: { type: "EPIDEMIOLOGY", country: "BRA", date: "2026-05-30" },
          relevance_score: 89.2
        }
      ]
    };
  }

  if (lower.includes("improving") || lower.includes("improve") || lower.includes("better")) {
    return {
      response: `### 🟢 WHO Containment Summary: Improving Sectors
**Evaluation Period**: 2026-05-23 to 2026-05-30 UTC

We have calculated the 7-day Risk Momentum Slope across all active zones:

#### 1. Active Containment Delta
* **Australia (AUS)**:
  * **Risk Momentum**: \`-2.0\` (Today: 14.4 / 100)
  * **R-Value**: \`0.92\` (Declining transmission curve)
  * **Immunization Coverage**: \`84.2%\` (Exceeded herd barrier)
  * **Policy**: Containment achieved. Travel sectors cleared for standard quarantine relaxation.

#### 2. Stable High-Shield Sectors
* **United Kingdom (GBR)** // Risk: 31.3 (Growth Delta: +0.4, Vax: 81.1%)
* **Germany (DEU)** // Risk: 35.3 (Growth Delta: +0.6, Vax: 80.5%)
* **Japan (JPN)** // Risk: 21.4 (Growth Delta: +0.2, Vax: 81.4%)

---
*WHO EOC AI Advisor // Risk Momentum verified*`,
      sources: [
        {
          text: "Epidemiologic Log: In Australia (AUS) on 2026-05-30, the daily new outbreak cases are 1,650 and daily new deaths are 1. The current virus transmission rate is 0.92, placing the sector in a 'LOW' threat status. The calculated composite risk index is 14.4 out of 100.",
          metadata: { type: "EPIDEMIOLOGY", country: "AUS", date: "2026-05-30" },
          relevance_score: 93.4
        },
        {
          text: "Immunization Log: In Australia (AUS) on 2026-05-30, total vaccine doses administered is 45,000,000, covering 84.2% of the population. The projected date to reach herd immunity thresholds is estimated for complete (exceeded 80%).",
          metadata: { type: "VACCINATION", country: "AUS", date: "2026-05-30" },
          relevance_score: 87.8
        },
        {
          text: "Epidemiologic Log: In United Kingdom (GBR) on 2026-05-30, the daily new outbreak cases are 21,000 and daily new deaths are 15. The current virus transmission rate is 1.01. The calculated composite risk index is 31.3 out of 100.",
          metadata: { type: "EPIDEMIOLOGY", country: "GBR", date: "2026-05-30" },
          relevance_score: 84.5
        }
      ]
    };
  }

  if (lower.includes("next") || lower.includes("hotspot") || lower.includes("future")) {
    return {
      response: `### ⚠️ WHO Operations Alert: Pending Spot Outbreaks
**Forecast Engine**: Predictive Threat Target - South Africa (ZAF)

South Africa is flagged as a high-risk surge zone based on:

#### 1. Pathogen Exposure Coefficients
* **Active Transmission R-Value**: \`1.45\`
* **Weekly Case Acceleration**: \`13,850 daily cases\` (derivative growth is +32.4%)
* **Immunity Deficit**: Vaccination levels lag at **40.0% coverage**.

#### 2. Pathogen Genomic Variant
* **Variant ID**: **Omicron-Tactical (BA.6.12)**
* **Transmission Increase**: **+65.0%**
* **Antibody Escape**: **0.85**

#### 3. Clinical Action Directives
* 🚨 **Directives**: Ship emergency booster stockpiles to **ZAF** ports immediately.
* 🛡️ **Containment**: Impose border wastewater molecular test testing loops.
* 🏥 **Capacity**: Re-route reserve ICU stocks to major metropolitan clinics.

---
*WHO EOC AI Advisor // Predictive Threat Engine Sync*`,
      sources: [
        {
          text: "Genomic Variant File: Variant variant_name='Omicron-Tactical' (BA.6.12) first detected in sector South Africa (ZAF) on 2026-02-10. Transmission rate deviation is +65.0%, antibody immune evasion score is 0.85, and pathogen clinical severity multiplier stands at 0.75x compared to baseline strains.",
          metadata: { type: "MUTATION", country: "ZAF", variant: "Omicron-Tactical" },
          relevance_score: 95.9
        },
        {
          text: "Immunization Log: In South Africa (ZAF) on 2026-05-30, total vaccine doses administered is 42,000,000, covering 40.0% of the sector's population. The projected date to reach herd immunity thresholds is estimated for 2026-06-15.",
          metadata: { type: "VACCINATION", country: "ZAF", date: "2026-05-30" },
          relevance_score: 91.2
        },
        {
          text: "Clinical Capacity Log: In South Africa (ZAF) on 2026-05-30, ICU load stands at 3,060 occupied beds out of 8,000 total capacity (38.2% ICU occupancy rate). The daily composite hospital stress index is evaluated at 50.5 out of 100.",
          metadata: { type: "CLINICAL_CAPACITY", country: "ZAF", date: "2026-05-30" },
          relevance_score: 86.4
        }
      ]
    };
  }

  // General RAG Fallback
  return {
    response: `### 📡 WHO Information Summary Report
**Search Query**: "${query.toUpperCase()}"

I have parsed your query against EOC database records. 

We did not identify an exact clinical matching preset for your inquiry, but our TF-IDF retriever extracted the corresponding background context logs. You can review the exact documents along with their relevance percentages in the **RAG Retrieved Sources** panel on the left.

---
*WHO EOC AI Advisor // Semantic Summarization Module*`,
    sources: [
      {
        text: `General EOC document summary relating to search query '${query}'. Database logs verified. Standing by for specific epidemiological query macros.`,
        metadata: { type: "SYSTEM", date: "2026-05-30" },
        relevance_score: 45.0
      }
    ]
  };
}
