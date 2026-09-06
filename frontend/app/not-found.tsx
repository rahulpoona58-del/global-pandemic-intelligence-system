"use client";

import React from "react";
import { AlertCircle, ArrowLeft } from "lucide-react";

export default function NotFound() {
  return (
    <div className="w-screen h-screen bg-[#F5F7FA] flex items-center justify-center p-6 font-sans">
      <div className="w-full max-w-md bg-white border border-slate-200 shadow-lg rounded-xl p-8 flex flex-col items-center text-center gap-6">
        
        <div className="w-12 h-12 rounded-full bg-amber-50 border border-amber-200 flex items-center justify-center text-[#ED6C02]">
          <AlertCircle className="w-6 h-6" />
        </div>

        <div className="flex flex-col gap-2">
          <h2 className="text-lg font-bold text-slate-800 tracking-tight">
            Vector Not Monitored (404)
          </h2>
          <p className="text-xs text-slate-500 font-medium leading-relaxed font-sans">
            The requested epidemiologic node coordinates are outside the registered WHO surveillance bounds.
          </p>
        </div>

        <button
          onClick={() => window.location.href = "/"}
          className="w-full h-10 rounded-md bg-[#0F4C81] hover:bg-[#0A3D69] text-xs font-semibold text-white tracking-wider uppercase flex items-center justify-center gap-2 transition-all shadow-sm"
        >
          <ArrowLeft className="w-4.5 h-4.5" />
          Return to situation room
        </button>

      </div>
    </div>
  );
}
