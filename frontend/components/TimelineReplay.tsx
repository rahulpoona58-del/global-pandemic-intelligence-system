"use client";

import React, { useState, useEffect } from "react";
import { Play, Pause, RotateCcw, FastForward, Sliders } from "lucide-react";

interface TimelineReplayProps {
  dates: string[];
  currentIndex: number;
  onIndexChange: (idx: number) => void;
}

export default function TimelineReplay({
  dates,
  currentIndex,
  onIndexChange
}: TimelineReplayProps) {
  const [isPlaying, setIsPlaying] = useState<boolean>(false);
  const [speed, setSpeed] = useState<number>(1); // 1x, 2x, 5x speed multipliers

  useEffect(() => {
    if (!isPlaying) return;

    // Standard interval = 1200ms, divided by the active speed multiplier
    const intervalTime = 1200 / speed;
    
    const timer = setInterval(() => {
      if (currentIndex < dates.length - 1) {
        onIndexChange(currentIndex + 1);
      } else {
        // Auto-pause at the end of the timeline
        setIsPlaying(false);
      }
    }, intervalTime);

    return () => clearInterval(timer);
  }, [isPlaying, currentIndex, dates.length, speed, onIndexChange]);

  const togglePlay = () => setIsPlaying(!isPlaying);

  const resetTimeline = () => {
    setIsPlaying(false);
    onIndexChange(0);
  };

  const cycleSpeed = () => {
    if (speed === 1) setSpeed(2);
    else if (speed === 2) setSpeed(5);
    else setSpeed(1);
  };

  const handleScrubberChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setIsPlaying(false);
    onIndexChange(parseInt(e.target.value));
  };

  const activeDate = dates[currentIndex] || "STANDBY";

  return (
    <div className="fixed bottom-4 left-4 right-4 z-50 glass-panel h-16 flex items-center justify-between px-6 border-zinc-800/80 rounded-lg shadow-2xl">
      
      {/* 1. Scrubber Playback Controls */}
      <div className="flex items-center gap-3">
        <button
          onClick={togglePlay}
          className={`w-9 h-9 rounded flex items-center justify-center border transition-all ${
            isPlaying
              ? "bg-emergency-amber/10 border-emergency-amber/40 text-emergency-amber hover:bg-emergency-amber/20"
              : "bg-cyber-500/10 border-cyber-500/30 text-cyber-400 hover:bg-cyber-500/20"
          }`}
          title={isPlaying ? "Pause Timeline Replay" : "Play Timeline Replay"}
        >
          {isPlaying ? <Pause className="w-4 h-4 fill-current" /> : <Play className="w-4 h-4 fill-current" />}
        </button>

        <button
          onClick={cycleSpeed}
          className="h-9 px-3 rounded flex items-center gap-1 bg-zinc-900 border border-zinc-800 text-zinc-400 hover:text-zinc-100 hover:bg-zinc-800 transition-all font-mono text-xs"
          title="Adjust Playback Speed"
        >
          <FastForward className="w-3.5 h-3.5" />
          <span>{speed}X</span>
        </button>

        <button
          onClick={resetTimeline}
          className="w-9 h-9 rounded flex items-center justify-center bg-zinc-900 border border-zinc-800 text-zinc-500 hover:text-zinc-300 hover:bg-zinc-800 transition-all"
          title="Reset Scrubber"
        >
          <RotateCcw className="w-4 h-4" />
        </button>
      </div>

      {/* 2. Chronological Scrubber Track */}
      <div className="flex-1 px-8 flex items-center gap-4">
        <span className="text-[10px] font-mono text-zinc-500 tracking-wider">DAY_01</span>
        
        <div className="flex-1 relative flex items-center">
          <input
            type="range"
            min="0"
            max={dates.length > 0 ? dates.length - 1 : 30}
            value={currentIndex}
            onChange={handleScrubberChange}
            className="w-full h-1 bg-zinc-800 rounded-lg appearance-none cursor-pointer accent-cyber-400 focus:outline-none"
            style={{
              background: `linear-gradient(to right, #22d3ee ${
                dates.length > 0 ? (currentIndex / (dates.length - 1)) * 100 : 0
              }%, #27272a 0%)`
            }}
          />
        </div>
        
        <span className="text-[10px] font-mono text-zinc-500 tracking-wider">
          DAY_{String(dates.length).padStart(2, "0")}
        </span>
      </div>

      {/* 3. Operational Time Frame Telemetry */}
      <div className="flex items-center gap-4 min-w-[200px] justify-end border-l border-zinc-800/80 pl-6 h-8">
        <div className="flex flex-col text-right">
          <span className="text-[9px] font-mono text-zinc-500 uppercase tracking-widest">
            HISTORICAL_FRAME_REPLAY
          </span>
          <span className="text-sm font-bold tech-mono text-cyber-400 glow-cyan tracking-wider">
            {activeDate.replace(/-/g, " // ")}
          </span>
        </div>
        <Sliders className="w-4 h-4 text-cyber-500 animate-pulse" />
      </div>

      {/* Custom CSS to format standard HTML input slider ranges */}
      <style jsx>{`
        input[type="range"]::-webkit-slider-thumb {
          -webkit-appearance: none;
          appearance: none;
          width: 12px;
          height: 12px;
          border-radius: 50%;
          background: #22d3ee;
          box-shadow: 0 0 8px #22d3ee, 0 0 16px rgba(34, 211, 238, 0.4);
          cursor: pointer;
          transition: transform 0.1s ease;
        }
        input[type="range"]::-webkit-slider-thumb:hover {
          transform: scale(1.3);
        }
      `}</style>
    </div>
  );
}
