"use client";

import React, { useEffect, useState } from "react";
import { Calendar, FastForward, Pause, Play, RotateCcw } from "lucide-react";

interface TimelineControlProps {
  dates: string[];
  currentIndex: number;
  onIndexChange: (index: number) => void;
  timeWindowDays?: number;
  onTimeWindowChange?: (days: number) => void;
}

export default function TimelineControl({
  dates,
  currentIndex,
  onIndexChange,
  timeWindowDays = 30,
  onTimeWindowChange,
}: TimelineControlProps) {
  const [isPlaying, setIsPlaying] = useState(false);
  const [speed, setSpeed] = useState<number>(1);

  useEffect(() => {
    if (!isPlaying || dates.length <= 1) return;

    const intervalTime = 1000 / speed;
    const timer = setInterval(() => {
      const nextIndex = currentIndex + 1;
      if (nextIndex >= dates.length) {
        setIsPlaying(false);
      } else {
        onIndexChange(nextIndex);
      }
    }, intervalTime);

    return () => clearInterval(timer);
  }, [isPlaying, speed, dates.length, currentIndex, onIndexChange]);

  const activeDateString = dates[currentIndex] || "No Observation Dates";

  return (
    <div className="eoc-panel px-4 py-3 flex flex-wrap items-center justify-between gap-2.5">
      {/* Left: Playback Controls */}
      <div className="flex items-center gap-2 shrink-0">
        <button
          type="button"
          onClick={() => {
            if (currentIndex >= dates.length - 1) onIndexChange(0);
            setIsPlaying((p) => !p);
          }}
          disabled={dates.length <= 1}
          aria-label={isPlaying ? "Pause timeline" : "Play timeline"}
          className={`w-8 h-8 rounded-md flex items-center justify-center border transition-colors disabled:opacity-40 ${
            isPlaying
              ? "bg-amber-500/20 border-amber-500/40 text-amber-300"
              : "bg-cyan-500/20 border-cyan-500/40 text-cyan-200 hover:bg-cyan-500/30"
          }`}
        >
          {isPlaying ? <Pause className="w-4 h-4" /> : <Play className="w-4 h-4 ml-0.5" />}
        </button>

        <button
          type="button"
          onClick={() => {
            setIsPlaying(false);
            onIndexChange(Math.max(0, dates.length - 1));
          }}
          disabled={dates.length === 0}
          aria-label="Reset timeline to latest date"
          className="w-8 h-8 rounded-md bg-[#060D1A] border border-[#1E2E4A] text-slate-300 hover:text-white flex items-center justify-center disabled:opacity-40"
        >
          <RotateCcw className="w-3.5 h-3.5" />
        </button>

        <button
          type="button"
          onClick={() => setSpeed((prev) => (prev === 1 ? 2 : prev === 2 ? 4 : 1))}
          className="h-8 px-2.5 rounded-md bg-[#060D1A] border border-[#1E2E4A] text-slate-200 text-xs tech-mono font-bold flex items-center gap-1 hover:border-cyan-500/40"
        >
          <FastForward className="w-3.5 h-3.5 text-cyan-400" />
          {speed}x
        </button>

        {onTimeWindowChange && (
          <div className="flex items-center gap-1 ml-1 bg-[#060D1A] border border-[#1E2E4A] rounded-md p-0.5 text-[10px] font-bold">
            {[
              { label: "14D", val: 14 },
              { label: "30D", val: 30 },
              { label: "ALL", val: 0 },
            ].map((w) => (
              <button
                key={w.label}
                type="button"
                onClick={() => onTimeWindowChange(w.val)}
                className={`px-2 py-1 rounded transition-colors ${
                  timeWindowDays === w.val
                    ? "bg-cyan-500/20 text-cyan-300 border border-cyan-500/40"
                    : "text-slate-400 hover:text-slate-200"
                }`}
              >
                {w.label}
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Center: Timeline Scrubber */}
      <div className="flex-1 flex items-center gap-3 min-w-[200px]">
        <span className="tech-mono text-[10px] text-slate-400 shrink-0">
          {dates[0] || "—"}
        </span>
        <input
          type="range"
          min={0}
          max={Math.max(0, dates.length - 1)}
          value={currentIndex}
          disabled={dates.length <= 1}
          onChange={(e) => {
            setIsPlaying(false);
            onIndexChange(parseInt(e.target.value, 10));
          }}
          aria-label="Historical observation date scrubber"
          className="w-full h-1.5 bg-[#1E2E4A] rounded-lg appearance-none cursor-pointer accent-cyan-400 disabled:opacity-40"
        />
        <span className="tech-mono text-[10px] text-slate-400 shrink-0">
          {dates[dates.length - 1] || "—"}
        </span>
      </div>

      {/* Right: Active Replay Date Readout */}
      <div className="flex items-center gap-2 bg-[#060D1A] border border-[#1E2E4A] px-3 py-1.5 rounded-md text-xs shrink-0">
        <Calendar className="w-3.5 h-3.5 text-cyan-400" />
        <span className="text-slate-400">Timeline:</span>
        <span className="tech-mono font-bold text-cyan-300">{activeDateString}</span>
        <span className="tech-mono text-[10px] text-slate-500">
          ({dates.length > 0 ? `${currentIndex + 1}/${dates.length}` : "0/0"})
        </span>
      </div>
    </div>
  );
}
