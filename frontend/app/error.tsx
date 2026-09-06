"use client";

import React, { useEffect } from "react";
import { AlertOctagon, RefreshCw } from "lucide-react";

interface ErrorProps {
  error: Error & { digest?: string };
  reset: () => void;
}

export default function Error({ error, reset }: ErrorProps) {
  useEffect(() => {
    console.error("EOC Boundary Failure Captured:", error);
  }, [error]);

  return (
    <div className="w-screen h-screen bg-[#F5F7FA] flex items-center justify-center p-6 font-sans">
      <div className="w-full max-w-md bg-white border border-slate-200 shadow-lg rounded-xl p-8 flex flex-col items-center text-center gap-6">
        
        <div className="w-12 h-12 rounded-full bg-red-50 border border-red-200 flex items-center justify-center text-[#D32F2F] animate-bounce">
          <AlertOctagon className="w-6 h-6" />
        </div>

        <div className="flex flex-col gap-2">
          <h2 className="text-lg font-bold text-slate-800 tracking-tight">
            EOC Systems Link Failure
          </h2>
          <p className="text-xs text-slate-500 font-medium leading-relaxed">
            The Situation Room dashboard lost synchronization with the primary telemetry network. 
            Detailed logs have been transmitted to EOC support.
          </p>
        </div>

        {error.message && (
          <div className="w-full bg-slate-50 border border-slate-200/50 rounded-md p-3 font-mono text-[9.5px] text-slate-600 text-left overflow-auto max-h-24">
            <span className="font-bold text-[#D32F2F] block mb-1">DIAGNOSTIC CRASH READOUT:</span>
            {error.message}
          </div>
        )}

        <div className="flex gap-3 w-full">
          <button
            onClick={() => window.location.reload()}
            className="flex-1 h-10 rounded-md border border-slate-200 hover:bg-slate-50 text-slate-700 text-xs font-semibold uppercase tracking-wider transition-all"
          >
            Hard Reload
          </button>
          <button
            onClick={() => reset()}
            className="flex-1 h-10 rounded-md bg-[#0F4C81] hover:bg-[#0A3D69] text-xs font-semibold text-white tracking-wider uppercase flex items-center justify-center gap-2 transition-all shadow-sm"
          >
            <RefreshCw className="w-4.5 h-4.5" />
            Reconnect Node
          </button>
        </div>

      </div>
    </div>
  );
}
