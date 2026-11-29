"use client";

import React, { useEffect, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  AlertTriangle,
  Bot,
  Clock,
  ExternalLink,
  Loader2,
  Send,
  ShieldAlert,
  Sparkles,
  User as UserIcon,
  X,
} from "lucide-react";
import { fetchEOC } from "@/lib/api";

interface Citation {
  source_name?: string;
  title?: string;
  url?: string;
  observation_date?: string;
}

interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  sources?: string[];
  citations?: Citation[];
  dataLastUpdated?: string | null;
  providerUsed?: string;
  disclaimer?: string;
  isError?: boolean;
  timestamp: string;
}

interface ChatTerminalProps {
  onClose: () => void;
  selectedCountryName: string;
  selectedCountryCode: string;
  token: string;
}

export default function ChatTerminal({
  onClose,
  selectedCountryName,
  selectedCountryCode,
  token,
}: ChatTerminalProps) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [inputValue, setInputValue] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Initial /api/advisor summary greeting grounded in backend telemetry
  const { data: advisorStatus } = useQuery<any>({
    queryKey: ["advisorSummary"],
    queryFn: () => fetchEOC("/api/advisor", token),
    retry: 1,
  });

  useEffect(() => {
    if (messages.length === 0) {
      setMessages([
        {
          id: "eoc-welcome",
          role: "assistant",
          content:
            advisorStatus?.summary ||
            `WHO Evidence-Based Pandemic Advisor ready. Active focus: ${selectedCountryName} (${selectedCountryCode}). Ask about observed outbreaks, country risk factor scores, anomaly explanations, forecasting bounds, healthcare capacity, or source freshness.`,
          providerUsed: advisorStatus?.provider_configured || "Grounded Database Engine",
          dataLastUpdated: advisorStatus?.data_last_updated || null,
          disclaimer:
            advisorStatus?.disclaimer ||
            "Operational surveillance intelligence only. Not a clinical or medical diagnosis tool.",
          timestamp: new Date().toISOString(),
        },
      ]);
    }
  }, [advisorStatus, selectedCountryName, selectedCountryCode, messages.length]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isLoading]);

  const sendQuery = async (queryText: string) => {
    const clean = queryText.trim();
    if (!clean || isLoading) return;

    const userMsg: Message = {
      id: `u-${Date.now()}`,
      role: "user",
      content: clean,
      timestamp: new Date().toISOString(),
    };

    setMessages((prev) => [...prev, userMsg]);
    setInputValue("");
    setIsLoading(true);

    try {
      const data = await fetchEOC<any>("/api/advisor/chat", token, {
        method: "POST",
        body: JSON.stringify({ query: clean }),
      });

      const assistantMsg: Message = {
        id: `a-${Date.now()}`,
        role: "assistant",
        content: data.response || "No intelligence summary returned.",
        sources: Array.isArray(data.sources) ? data.sources : [],
        citations: Array.isArray(data.citations) ? data.citations : [],
        dataLastUpdated: data.data_last_updated || null,
        providerUsed: data.provider_used || "EOC Evidence Engine",
        disclaimer:
          data.disclaimer ||
          "Decision-support summary grounded in database observations & forecasts; not medical advice.",
        timestamp: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, assistantMsg]);
    } catch (err: any) {
      setMessages((prev) => [
        ...prev,
        {
          id: `err-${Date.now()}`,
          role: "assistant",
          content: `Advisor request failed: ${err?.message || "Unable to reach /api/advisor/chat."}`,
          isError: true,
          timestamp: new Date().toISOString(),
        },
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  const quickQueries = [
    `Explain risk score factors and anomalies for ${selectedCountryName}`,
    `Summarize current outbreak surveillance and healthcare capacity`,
    `Compare vaccination coverage and forecast trends for ${selectedCountryName}`,
    `What is the freshness status of WHO and CDC data feeds?`,
  ];

  return (
    <div className="fixed inset-0 z-50 bg-[#020611]/75 backdrop-blur-sm flex items-center justify-center p-3 sm:p-6">
      <div className="eoc-panel w-full max-w-3xl h-[85vh] max-h-[760px] flex flex-col overflow-hidden shadow-2xl border-cyan-500/30">
        {/* Top Bar */}
        <div className="px-4 py-3 border-b border-[#1E2E4A] bg-[#0B1526] flex items-center justify-between gap-3 shrink-0">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-cyan-500/15 border border-cyan-500/40 flex items-center justify-center text-cyan-300">
              <Bot className="w-4 h-4" />
            </div>
            <div>
              <h2 className="text-xs font-bold uppercase tracking-wider text-slate-100 flex items-center gap-2">
                WHO Evidence-Based AI Pandemic Advisor
                <span className="text-[9px] px-1.5 py-0.5 rounded bg-emerald-500/15 border border-emerald-500/30 text-emerald-300">
                  RETRIEVAL GROUNDED
                </span>
              </h2>
              <p className="text-[10px] text-slate-400">
                Focus: {selectedCountryName} ({selectedCountryCode}) · Distinguishes observed telemetry from forecasts
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={onClose}
            aria-label="Close AI Pandemic Advisor"
            className="p-1.5 rounded-md bg-[#060D1A] border border-[#1E2E4A] text-slate-400 hover:text-slate-100"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Non-Medical Advisory Banner */}
        <div className="px-4 py-1.5 bg-amber-500/10 border-b border-amber-500/20 text-[10px] text-amber-200 flex items-center gap-2 shrink-0">
          <ShieldAlert className="w-3.5 h-3.5 text-amber-400 shrink-0" />
          <span>
            Evidence-based epidemiological intelligence assistant. Not a medical diagnosis tool or clinical advisory system.
          </span>
        </div>

        {/* Quick Prompts */}
        <div className="px-4 py-2 border-b border-[#1E2E4A] bg-[#060D1A]/80 flex flex-wrap gap-1.5 shrink-0">
          {quickQueries.map((q) => (
            <button
              key={q}
              type="button"
              onClick={() => sendQuery(q)}
              disabled={isLoading}
              className="text-[10px] px-2.5 py-1 rounded-md bg-[#111E33] hover:bg-cyan-500/15 border border-[#1E2E4A] hover:border-cyan-500/40 text-slate-300 hover:text-cyan-200 transition-colors flex items-center gap-1 disabled:opacity-50"
            >
              <Sparkles className="w-2.5 h-2.5 text-cyan-400" />
              {q}
            </button>
          ))}
        </div>

        {/* Chat Stream */}
        <div className="flex-1 overflow-y-auto p-4 flex flex-col gap-4 bg-[#060D1A]">
          {messages.map((msg) => (
            <div
              key={msg.id}
              className={`flex gap-2.5 ${msg.role === "user" ? "justify-end" : "justify-start"}`}
            >
              {msg.role === "assistant" && (
                <div className="w-7 h-7 rounded-md bg-[#111E33] border border-[#1E2E4A] flex items-center justify-center text-cyan-400 shrink-0 mt-0.5">
                  {msg.isError ? (
                    <AlertTriangle className="w-3.5 h-3.5 text-rose-400" />
                  ) : (
                    <Bot className="w-3.5 h-3.5" />
                  )}
                </div>
              )}

              <div
                className={`max-w-[85%] rounded-lg p-3 text-xs leading-relaxed border ${
                  msg.role === "user"
                    ? "bg-cyan-500/15 border-cyan-500/40 text-slate-100"
                    : msg.isError
                    ? "bg-rose-500/10 border-rose-500/30 text-rose-200"
                    : "bg-[#0B1526] border-[#1E2E4A] text-slate-200"
                }`}
              >
                <div className="whitespace-pre-wrap">{msg.content}</div>

                {/* Citations & Provenance */}
                {msg.citations && msg.citations.length > 0 && (
                  <div className="mt-2.5 pt-2 border-t border-[#1E2E4A] flex flex-col gap-1">
                    <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400">
                      Supporting Data Sources
                    </span>
                    <div className="flex flex-wrap gap-1.5">
                      {msg.citations.map((cit, idx) =>
                        cit.url ? (
                          <a
                            key={idx}
                            href={cit.url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-[#060D1A] border border-cyan-500/30 text-cyan-300 hover:underline text-[10px]"
                          >
                            {cit.source_name || cit.title || "Source"}
                            {cit.observation_date ? ` (${cit.observation_date})` : ""}
                            <ExternalLink className="w-2.5 h-2.5" />
                          </a>
                        ) : (
                          <span
                            key={idx}
                            className="inline-flex items-center px-2 py-0.5 rounded bg-[#060D1A] border border-[#1E2E4A] text-slate-300 text-[10px]"
                          >
                            {cit.source_name || cit.title || "DB Telemetry"}
                            {cit.observation_date ? ` (${cit.observation_date})` : ""}
                          </span>
                        )
                      )}
                    </div>
                  </div>
                )}

                {msg.sources && msg.sources.length > 0 && (!msg.citations || msg.citations.length === 0) && (
                  <div className="mt-2 pt-2 border-t border-[#1E2E4A] flex flex-wrap gap-1">
                    {msg.sources.map((src, i) => (
                      <span
                        key={i}
                        className="text-[10px] px-1.5 py-0.5 rounded bg-[#111E33] border border-[#1E2E4A] text-slate-300"
                      >
                        {src}
                      </span>
                    ))}
                  </div>
                )}

                {msg.role === "assistant" && !msg.isError && (
                  <div className="mt-2 pt-1.5 border-t border-[#1E2E4A]/70 flex flex-wrap items-center justify-between gap-2 text-[10px] text-slate-400">
                    <span className="tech-mono">Engine: {msg.providerUsed || "EOC Advisor"}</span>
                    <span className="flex items-center gap-1 tech-mono">
                      <Clock className="w-3 h-3 text-cyan-400" />
                      Data Updated:{" "}
                      {msg.dataLastUpdated
                        ? new Date(msg.dataLastUpdated).toLocaleString()
                        : "Live DB Snapshot"}
                    </span>
                  </div>
                )}
              </div>

              {msg.role === "user" && (
                <div className="w-7 h-7 rounded-md bg-cyan-500/20 border border-cyan-500/40 flex items-center justify-center text-cyan-300 shrink-0 mt-0.5">
                  <UserIcon className="w-3.5 h-3.5" />
                </div>
              )}
            </div>
          ))}

          {isLoading && (
            <div className="flex items-center gap-2 text-xs text-cyan-300 font-mono">
              <Loader2 className="w-4 h-4 animate-spin" />
              Querying database observations, risk factors, and ML forecasts...
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>

        {/* Input Form */}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            sendQuery(inputValue);
          }}
          className="p-3 border-t border-[#1E2E4A] bg-[#0B1526] flex items-center gap-2 shrink-0"
        >
          <input
            type="text"
            value={inputValue}
            onChange={(e) => setInputValue(e.target.value)}
            placeholder={`Ask about outbreaks, anomalies, risk scores, or capacity in ${selectedCountryName}...`}
            disabled={isLoading}
            className="flex-1 min-w-0 bg-[#060D1A] border border-[#1E2E4A] focus:border-cyan-400 rounded-md px-3 py-2 text-xs text-slate-100 placeholder-slate-500 focus:outline-none"
          />
          <button
            type="submit"
            disabled={isLoading || !inputValue.trim()}
            className="px-4 py-2 rounded-md bg-cyan-500/25 hover:bg-cyan-500/35 border border-cyan-500/50 text-cyan-200 text-xs font-bold flex items-center gap-1.5 disabled:opacity-40"
          >
            <Send className="w-3.5 h-3.5" />
            Ask
          </button>
        </form>
      </div>
    </div>
  );
}
