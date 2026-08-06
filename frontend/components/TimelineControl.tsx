"use client";

import React, { useEffect, useState, useRef } from "react";
import { Play, Pause, FastForward, Calendar, Clock, RotateCcw, ChevronRight } from "lucide-react";

interface TimelineControlProps {
  dates: string[];
  currentIndex: number;
  onIndexChange: (index: number) => void;
}

export default function TimelineControl({
  dates,
  currentIndex,
  onIndexChange
}: TimelineControlProps) {
  const [isPlaying, setIsPlaying] = useState<boolean>(false);
  const [speed, setSpeed] = useState<number>(1);
  const timerRef = useRef<NodeJS.Timeout | null>(null);

  // Playback timer loop
  useEffect(() => {
    if (isPlaying) {
      const intervalDuration = 1000 / speed;
      timerRef.current = setInterval(() => {
        if (currentIndex >= dates.length - 1) {
          setIsPlaying(false);
        } else {
          onIndexChange(currentIndex + 1);
        }
      }, intervalDuration);
    } else {
      if (timerRef.current) clearInterval(timerRef.current);
    }

    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
    };
  }, [isPlaying, speed, dates.length, currentIndex, onIndexChange]);

  const togglePlay = () => {
    setIsPlaying(!isPlaying);
  };

  const cycleSpeed = () => {
    if (speed === 1) setSpeed(2);
    else if (speed === 2) setSpeed(5);
    else setSpeed(1);
  };

  const handleReset = () => {
    setIsPlaying(false);
    onIndexChange(0);
  };

  const activeDateString = dates[currentIndex] || "2026-05-30";

  return (
    <div className="fixed bottom-4 left-4 right-4 z-50 pointer-events-auto">
      <div className="w-full bg-white border border-slate-200 h-14 flex items-center justify-between px-6 rounded-lg shadow-md">
        
        {/* Playback Control Buttons */}
        <div className="flex items-center gap-3 shrink-0">
          {/* Play/Pause Button */}
          <button
            onClick={togglePlay}
            className={`w-9 h-9 rounded-full flex items-center justify-center border font-bold transition-all ${
              isPlaying 
                ? "bg-[#0F4C81] border-[#0F4C81] text-white" 
                : "bg-slate-50 border-slate-200 text-slate-600 hover:bg-slate-100"
            }`}
            title={isPlaying ? "Pause Playback" : "Start Playback"}
          >
            {isPlaying ? <Pause className="w-4 h-4" /> : <Play className="w-4 h-4 fill-current pl-0.5" />}
          </button>

          {/* Speed multiplier Button */}
          <button
            onClick={cycleSpeed}
            className="h-8 px-2.5 rounded-md border border-slate-200 bg-slate-50 text-[10px] font-bold text-slate-600 hover:bg-slate-100 flex items-center gap-1 uppercase tracking-wider shrink-0"
            title="Change Playback Speed (1x, 2x, 5x)"
          >
            <FastForward className="w-3.5 h-3.5" />
            <span>{speed}x speed</span>
          </button>

          {/* Reset Button */}
          <button
            onClick={handleReset}
            className="w-8 h-8 rounded-md border border-slate-200 bg-slate-50 text-slate-500 hover:bg-slate-100 flex items-center justify-center shrink-0"
            title="Reset to Day 1"
          >
            <RotateCcw className="w-3.5 h-3.5" />
          </button>
        </div>

        {/* Chronological Timeline Scrubber */}
        <div className="flex-1 mx-8 flex items-center gap-3">
          <span className="text-[9px] font-bold text-slate-400 tracking-wider uppercase font-mono">
            DAY 1
          </span>
          
          <div className="flex-1 relative flex items-center">
            <input
              type="range"
              min="0"
              max={dates.length - 1}
              value={currentIndex}
              onChange={(e) => onIndexChange(Number(e.target.value))}
              className="w-full h-1 bg-slate-100 border border-slate-200 rounded-lg appearance-none cursor-pointer focus:outline-none"
              style={{
                background: `linear-gradient(to right, #0F4C81 ${
                  (currentIndex / (dates.length - 1)) * 100
                }%, #F1F5F9 ${(currentIndex / (dates.length - 1)) * 100}%)`,
              }}
            />
          </div>

          <span className="text-[9px] font-bold text-slate-400 tracking-wider uppercase font-mono">
            DAY {dates.length}
          </span>
        </div>

        {/* UTC Calendar display readout */}
        <div className="flex items-center gap-4 text-slate-700 shrink-0">
          <div className="flex items-center gap-2 border border-slate-200 bg-slate-50 px-3.5 py-1.5 rounded-md text-xs font-semibold">
            <Calendar className="w-4 h-4 text-[#0F4C81]" />
            <span className="text-slate-400 font-medium">Replay Date:</span>
            <span className="text-[#0F4C81] font-bold tracking-wide">
              {activeDateString}
            </span>
          </div>

          <div className="hidden sm:flex items-center gap-1 text-[10px] font-bold text-slate-400 uppercase tracking-wider font-mono">
            <span>Index: D{currentIndex + 1}</span>
            <ChevronRight className="w-3 h-3 text-slate-300" />
          </div>
        </div>
      </div>
      
      {/* Input slider custom styles injection */}
      <style jsx>{`
        input[type="range"]::-webkit-slider-thumb {
          -webkit-appearance: none;
          appearance: none;
          width: 14px;
          height: 14px;
          border-radius: 50%;
          background: #0F4C81;
          cursor: pointer;
          border: 2px solid #FFFFFF;
          box-shadow: 0 1px 3px rgba(0,0,0,0.15);
          transition: all 0.15s ease;
        }
        input[type="range"]::-webkit-slider-thumb:hover {
          transform: scale(1.15);
          background: #0A3D69;
        }
      `}</style>
    </div>
  );
}
