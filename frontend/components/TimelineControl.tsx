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
  const [speed, setSpeed] = useState<number>(1); // 1x, 2x, 5x speed multipliers
  const timerRef = useRef<NodeJS.Timeout | null>(null);

  // Playback timer loop
  useEffect(() => {
    if (isPlaying) {
      const intervalDuration = 1000 / speed;
      timerRef.current = setInterval(() => {
        if (currentIndex >= dates.length - 1) {
          setIsPlaying(false); // reach the end of timeline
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
    <div className="fixed bottom-3 left-4 right-4 z-50 pointer-events-auto">
      <div className="w-full glass-panel h-14 flex items-center justify-between px-6 border-zinc-800/80 rounded-lg shadow-2xl">
        
        {/* Playback Control Buttons */}
        <div className="flex items-center gap-3 shrink-0">
          {/* Play/Pause Button */}
          <button
            onClick={togglePlay}
            className={`w-9 h-9 rounded-full flex items-center justify-center border font-bold transition-all ${
              isPlaying 
                ? "bg-cyber-500/10 border-cyber-500/40 text-cyber-400 glow-cyan animate-pulse" 
                : "bg-zinc-900 border-zinc-800 text-zinc-400 hover:text-zinc-200 hover:bg-zinc-800"
            }`}
            title={isPlaying ? "Pause Timeline Replay" : "Play Timeline Replay"}
          >
            {isPlaying ? <Pause className="w-4 h-4" /> : <Play className="w-4 h-4 fill-current pl-0.5" />}
          </button>

          {/* Speed multiplier Button */}
          <button
            onClick={cycleSpeed}
            className="h-7 px-2.5 rounded border border-zinc-800 bg-zinc-900 text-[9px] font-mono font-bold text-zinc-400 hover:text-zinc-200 hover:bg-zinc-850 flex items-center gap-1 uppercase tracking-widest shrink-0"
            title="Change Playback Speed (1x, 2x, 5x)"
          >
            <FastForward className="w-3.5 h-3.5" />
            <span>{speed}X SPEED</span>
          </button>

          {/* Reset Button */}
          <button
            onClick={handleReset}
            className="w-7 h-7 rounded border border-zinc-800 bg-zinc-900 text-zinc-500 hover:text-zinc-300 hover:bg-zinc-850 flex items-center justify-center shrink-0"
            title="Reset Timeline to Day 1"
          >
            <RotateCcw className="w-3.5 h-3.5" />
          </button>
        </div>

        {/* Chronological Timeline Scrubber */}
        <div className="flex-1 mx-8 flex items-center gap-4">
          <span className="text-[8px] font-mono font-bold text-zinc-600 tracking-widest uppercase">
            DAY_1
          </span>
          
          <div className="flex-1 relative flex items-center">
            {/* Input range scrubber */}
            <input
              type="range"
              min="0"
              max={dates.length - 1}
              value={currentIndex}
              onChange={(e) => onIndexChange(Number(e.target.value))}
              className="w-full h-1 bg-zinc-900 border border-zinc-800 rounded-lg appearance-none cursor-pointer focus:outline-none accent-cyber-500"
              style={{
                background: `linear-gradient(to right, #06b6d4 ${
                  (currentIndex / (dates.length - 1)) * 100
                }%, #18181b ${(currentIndex / (dates.length - 1)) * 100}%)`,
              }}
            />
          </div>

          <span className="text-[8px] font-mono font-bold text-zinc-600 tracking-widest uppercase">
            DAY_{dates.length}
          </span>
        </div>

        {/* UTC Calendar display readout */}
        <div className="flex items-center gap-4 tech-mono text-zinc-300 shrink-0">
          <div className="flex items-center gap-2 border border-zinc-900 bg-zinc-950 px-3.5 py-1.5 rounded text-xs">
            <Calendar className="w-4 h-4 text-cyber-400" />
            <span className="text-zinc-500">OPERATIONAL_DATE:</span>
            <span className="text-cyber-400 font-bold glow-cyan tracking-wider">
              {activeDateString}
            </span>
          </div>

          <div className="hidden sm:flex items-center gap-1.5 text-[9px] font-mono text-zinc-500 uppercase tracking-widest font-bold">
            <span>INDEX: D{currentIndex + 1}</span>
            <ChevronRight className="w-3 h-3 text-zinc-700" />
          </div>
        </div>
      </div>
      
      {/* Input slider custom styles injection */}
      <style jsx>{`
        input[type="range"]::-webkit-slider-thumb {
          -webkit-appearance: none;
          appearance: none;
          width: 12px;
          height: 12px;
          border-radius: 50%;
          background: #06b6d4;
          cursor: pointer;
          border: 2px solid #09090b;
          box-shadow: 0 0 10px #06b6d4;
          transition: all 0.15s ease;
        }
        input[type="range"]::-webkit-slider-thumb:hover {
          background: #ffffff;
          box-shadow: 0 0 15px #ffffff;
          transform: scale(1.15);
        }
      `}</style>
    </div>
  );
}
