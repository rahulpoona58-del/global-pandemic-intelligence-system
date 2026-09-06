"use client";

import React from "react";
import { Globe } from "lucide-react";

export default function Loading() {
  return (
    <div className="w-screen h-screen overflow-hidden bg-[#F5F7FA] p-6 flex flex-col gap-6 font-sans">
      
      {/* 1. TOP Threat Banner Skeleton */}
      <div className="w-full h-16 bg-white border border-slate-200 rounded-lg p-4 flex justify-between items-center shadow-sm shrink-0">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-full bg-slate-200 animate-pulse shrink-0" />
          <div className="flex flex-col gap-1.5">
            <div className="h-3 w-32 bg-slate-200 animate-pulse rounded" />
            <div className="h-2.5 w-48 bg-slate-200 animate-pulse rounded" />
          </div>
        </div>
        <div className="flex gap-4">
          <div className="h-8 w-24 bg-slate-200 animate-pulse rounded-md" />
          <div className="h-8 w-24 bg-slate-200 animate-pulse rounded-md" />
          <div className="h-8 w-24 bg-slate-200 animate-pulse rounded-md" />
        </div>
      </div>

      {/* 2. Middle HUD Split Grid */}
      <div className="flex-1 flex gap-6 overflow-hidden">
        
        {/* Left Outbreak Feed Skeleton */}
        <div className="w-80 border border-slate-200 bg-white rounded-lg flex flex-col overflow-hidden shrink-0 shadow-sm">
          <div className="h-10 border-b border-slate-100 bg-slate-50 px-4 flex items-center justify-between shrink-0">
            <div className="h-3.5 w-24 bg-slate-200 animate-pulse rounded" />
            <div className="h-5 w-12 bg-slate-200 animate-pulse rounded-full" />
          </div>
          <div className="flex-1 p-4 flex flex-col gap-4 overflow-y-auto">
            {[1, 2, 3, 4].map((i) => (
              <div key={i} className="border border-slate-100 rounded-lg p-3 flex flex-col gap-2.5">
                <div className="flex justify-between items-center">
                  <div className="h-3 w-20 bg-slate-200 animate-pulse rounded" />
                  <div className="h-4.5 w-16 bg-slate-200 animate-pulse rounded-full" />
                </div>
                <div className="h-3 w-full bg-slate-200 animate-pulse rounded" />
                <div className="h-3 w-3/4 bg-slate-200 animate-pulse rounded" />
                <div className="h-2.5 w-16 bg-slate-200 animate-pulse rounded mt-1" />
              </div>
            ))}
          </div>
        </div>

        {/* Center World Map Placeholder Skeleton */}
        <div className="flex-1 border border-slate-200 bg-white rounded-lg relative overflow-hidden flex items-center justify-center shadow-sm">
          {/* Animated Map grid overlays */}
          <div 
            className="absolute inset-0 opacity-20 pointer-events-none" 
            style={{
              backgroundImage: "linear-gradient(to right, #94A3B8 1px, transparent 1px), linear-gradient(to bottom, #94A3B8 1px, transparent 1px)",
              backgroundSize: "40px 40px"
            }}
          />
          <div className="flex flex-col items-center gap-3 z-10 text-slate-400">
            <Globe className="w-12 h-12 text-slate-300 animate-spin-slow" />
            <span className="text-[10px] font-bold text-slate-400 uppercase tracking-widest font-mono">
              Loading Vector Projection coordinates...
            </span>
          </div>
        </div>

        {/* Right Forecast Engine Skeleton */}
        <div className="w-80 border border-slate-200 bg-white rounded-lg flex flex-col overflow-hidden shrink-0 shadow-sm">
          <div className="h-10 border-b border-slate-100 bg-slate-50 px-4 flex items-center justify-between shrink-0">
            <div className="h-3.5 w-24 bg-slate-200 animate-pulse rounded" />
            <div className="h-5 w-12 bg-slate-200 animate-pulse rounded-full" />
          </div>
          <div className="flex-1 p-4 flex flex-col gap-4 overflow-y-auto">
            <div className="h-40 bg-slate-100 rounded-lg animate-pulse" />
            <div className="grid grid-cols-2 gap-3 mt-2">
              <div className="h-14 bg-slate-50 border border-slate-100 rounded-lg p-2.5 flex flex-col gap-1.5">
                <div className="h-2.5 w-12 bg-slate-200 animate-pulse rounded" />
                <div className="h-4.5 w-16 bg-slate-200 animate-pulse rounded" />
              </div>
              <div className="h-14 bg-slate-50 border border-slate-100 rounded-lg p-2.5 flex flex-col gap-1.5">
                <div className="h-2.5 w-12 bg-slate-200 animate-pulse rounded" />
                <div className="h-4.5 w-16 bg-slate-200 animate-pulse rounded" />
              </div>
            </div>
          </div>
        </div>

      </div>

      {/* 3. Bottom Scrubber Timeline Control Skeleton */}
      <div className="w-full h-14 bg-white border border-slate-200 rounded-lg p-4 flex items-center justify-between shadow-sm shrink-0">
        <div className="h-8 w-8 bg-slate-200 animate-pulse rounded-full" />
        <div className="flex-1 mx-6 h-2 bg-slate-200 animate-pulse rounded animate-pulse" />
        <div className="h-8 w-16 bg-slate-200 animate-pulse rounded-md" />
      </div>

    </div>
  );
}
