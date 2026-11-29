"use client";

import React from "react";
import { Database, CheckCircle2, AlertTriangle, Clock, ExternalLink, XCircle, X } from "lucide-react";
import { IngestionStatusResponse } from "@/lib/api";

interface DataSourcesPanelProps {
  ingestionStatus: IngestionStatusResponse | null | undefined;
  isLoading: boolean;
  isError: boolean;
  onRetry: () => void;
  onClose?: () => void;
}

export default function DataSourcesPanel({
  ingestionStatus,
  isLoading,
  isError,
  onRetry,
  onClose,
}: DataSourcesPanelProps) {
  return (
    <div className="eoc-panel p-4 flex flex-col gap-3">
      <div className="flex items-center justify-between gap-2 border-b border-[#1E2E4A] pb-2.5">
        <div className="flex items-center gap-2">
          <Database className="w-4 h-4 text-emerald-400" />
          <div>
            <h3 className="text-xs font-bold text-slate-100 uppercase tracking-wider tech-mono">
              Data Source &amp; Freshness Monitor
            </h3>
            <p className="text-[10px] text-slate-400">
              Verified upstream feeds, observation cutoffs, and last successful update timestamps.
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          {ingestionStatus && (
            <span
              className={`px-2 py-0.5 rounded text-[10px] font-bold tech-mono border ${
                ingestionStatus.overall_availability === "HEALTHY"
                  ? "bg-emerald-500/15 border-emerald-500/40 text-emerald-300"
                  : ingestionStatus.overall_availability === "DEGRADED"
                  ? "bg-amber-500/15 border-amber-500/40 text-amber-300"
                  : "bg-rose-500/15 border-rose-500/40 text-rose-300"
              }`}
            >
              {ingestionStatus.overall_availability}
            </span>
          )}
          {onClose && (
            <button
              onClick={onClose}
              className="w-7 h-7 rounded-lg bg-[#111E33] border border-[#1E2E4A] text-slate-400 hover:text-slate-100 flex items-center justify-center"
            >
              <X className="w-3.5 h-3.5" />
            </button>
          )}
        </div>
      </div>

      {isLoading ? (
        <div className="py-6 text-center text-xs text-slate-400">Checking source freshness...</div>
      ) : isError ? (
        <div className="p-3 rounded-lg bg-rose-500/10 border border-rose-500/30 flex items-center justify-between gap-3">
          <span className="text-xs text-rose-300">Unable to load source freshness telemetry from `/api/ingestion/status`.</span>
          <button onClick={onRetry} className="px-2.5 py-1 rounded bg-rose-600 text-white text-[10px] font-bold uppercase">
            Retry
          </button>
        </div>
      ) : !ingestionStatus || ingestionStatus.sources.length === 0 ? (
        <div className="py-6 text-center text-xs text-slate-400">
          No external ingestion runs recorded yet. Existing persisted baseline datasets remain active.
        </div>
      ) : (
        <>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-[11px]">
            <div className="eoc-subcard p-2.5">
              <span className="text-[9px] text-slate-400 uppercase block">Monitored Feeds</span>
              <span className="text-sm font-bold text-slate-100 tech-mono">{ingestionStatus.total_sources}</span>
            </div>
            <div className="eoc-subcard p-2.5">
              <span className="text-[9px] text-slate-400 uppercase block">Available</span>
              <span className="text-sm font-bold text-emerald-400 tech-mono">{ingestionStatus.available_sources}</span>
            </div>
            <div className="eoc-subcard p-2.5">
              <span className="text-[9px] text-slate-400 uppercase block">Normalized Records</span>
              <span className="text-sm font-bold text-sky-400 tech-mono">
                {ingestionStatus.total_public_health_records.toLocaleString()}
              </span>
            </div>
            <div className="eoc-subcard p-2.5">
              <span className="text-[9px] text-slate-400 uppercase block">Last Global Sync</span>
              <span className="text-xs font-bold text-slate-200 tech-mono truncate block">
                {ingestionStatus.last_successful_global_sync
                  ? new Date(ingestionStatus.last_successful_global_sync).toISOString().replace("T", " ").slice(0, 16) + "Z"
                  : "Never"}
              </span>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-2.5">
            {ingestionStatus.sources.map((src) => {
              const isOk = src.availability_status === "AVAILABLE";
              const isStale = src.availability_status === "STALE";
              return (
                <div
                  key={src.source_name}
                  className="eoc-subcard p-3 flex flex-col justify-between gap-2 text-xs"
                >
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <div className="font-bold text-slate-100 text-[11px] leading-snug">{src.source_name}</div>
                      <span className="text-[9px] text-slate-400 tech-mono uppercase">{src.source_type}</span>
                    </div>
                    <span
                      className={`px-1.5 py-0.5 rounded text-[9px] font-bold tech-mono flex items-center gap-1 shrink-0 ${
                        isOk
                          ? "bg-emerald-500/15 text-emerald-300 border border-emerald-500/30"
                          : isStale
                          ? "bg-amber-500/15 text-amber-300 border border-amber-500/30"
                          : "bg-rose-500/15 text-rose-300 border border-rose-500/30"
                      }`}
                    >
                      {isOk ? (
                        <CheckCircle2 className="w-2.5 h-2.5" />
                      ) : isStale ? (
                        <Clock className="w-2.5 h-2.5" />
                      ) : (
                        <XCircle className="w-2.5 h-2.5" />
                      )}
                      {src.availability_status}
                    </span>
                  </div>

                  <div className="text-[10px] text-slate-400 space-y-0.5">
                    <div>
                      Latest Observation: <strong className="text-slate-200 tech-mono">{src.latest_observation_date || "N/A"}</strong>
                    </div>
                    <div>
                      Last Success:{" "}
                      <strong className="text-slate-200 tech-mono">
                        {src.last_successful_update ? src.last_successful_update.slice(0, 19).replace("T", " ") + "Z" : "Never"}
                      </strong>
                    </div>
                    <div>
                      Stored Rows: <strong className="text-sky-300 tech-mono">{src.total_records_stored.toLocaleString()}</strong>
                    </div>
                  </div>

                  {!isOk && (
                    <div className="text-[9.5px] text-amber-300 bg-amber-500/10 border border-amber-500/20 rounded px-2 py-1 flex items-start gap-1.5">
                      <AlertTriangle className="w-3 h-3 shrink-0 mt-0.5" />
                      <span>{src.status_message}</span>
                    </div>
                  )}

                  {src.source_url && (
                    <a
                      href={src.source_url}
                      target="_blank"
                      rel="noreferrer"
                      className="text-[10px] text-sky-400 hover:text-sky-300 flex items-center gap-1 truncate pt-1 border-t border-[#1E2E4A]"
                    >
                      <ExternalLink className="w-3 h-3 shrink-0" />
                      <span className="truncate">{src.source_url}</span>
                    </a>
                  )}
                </div>
              );
            })}
          </div>
        </>
      )}
    </div>
  );
}
