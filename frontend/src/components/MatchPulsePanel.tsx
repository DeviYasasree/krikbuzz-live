import React from 'react';
import { Activity, TrendingDown, TrendingUp, Minus } from 'lucide-react';
import type { MatchPulse } from '../types';

export const MatchPulsePanel: React.FC<{ pulse: MatchPulse }> = ({ pulse }) => {
  const score = pulse.momentum_score ?? 0;
  // Convert -100..+100 to 0..100 for bar positioning
  const meterPct = Math.max(0, Math.min(100, (score + 100) / 2));

  const TrendIcon =
    pulse.trend === 'rising'
      ? TrendingUp
      : pulse.trend === 'falling'
      ? TrendingDown
      : Minus;

  const badgeClass =
    pulse.dominant_side === 'batting'
      ? 'bg-pitch-500/15 text-pitch-400 border-pitch-500/30'
      : pulse.dominant_side === 'bowling'
      ? 'bg-red-500/15 text-red-300 border-red-500/30'
      : 'bg-obsidian-800 text-slate-300 border-obsidian-700';

  // Simple responsive SVG sparkline from timeline
  const points = pulse.timeline || [];
  const width = 320;
  const height = 72;
  const midY = height / 2;
  let polyline = '';
  if (points.length >= 2) {
    polyline = points
      .map((pt, idx) => {
        const x = (idx / (points.length - 1)) * width;
        const y = midY - (pt.momentum / 100) * (height * 0.42);
        return `${x.toFixed(1)},${y.toFixed(1)}`;
      })
      .join(' ');
  }

  return (
    <div className="broadcast-card p-4">
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-center gap-2">
          <Activity className="h-4 w-4 text-pitch-400" />
          <h3 className="text-sm font-semibold text-white">Match Pulse</h3>
          <span className="rounded bg-obsidian-800 px-1.5 py-0.5 text-[10px] font-medium uppercase tracking-wider text-slate-400">
            Momentum
          </span>
        </div>
        <span
          className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[11px] font-medium ${badgeClass}`}
        >
          <TrendIcon className="h-3 w-3" />
          {pulse.label}
        </span>
      </div>

      <p className="mt-2.5 text-xs leading-relaxed text-slate-300">{pulse.explanation}</p>

      {/* Momentum Gauge */}
      <div className="mt-4">
        <div className="mb-1.5 flex items-center justify-between text-[11px] text-slate-400 tabular-nums">
          <span>Bowling Edge</span>
          <span className="font-mono font-semibold text-white">
            {score > 0 ? `+${score}` : score}
          </span>
          <span>Batting Edge</span>
        </div>
        <div className="relative h-2 w-full overflow-hidden rounded-full bg-obsidian-800">
          <div className="absolute left-1/2 top-0 h-full w-px bg-obsidian-700 z-10" />
          {score >= 0 ? (
            <div
              className="absolute top-0 h-full rounded-r-full bg-pitch-500 transition-all duration-300"
              style={{ left: '50%', width: `${meterPct - 50}%` }}
            />
          ) : (
            <div
              className="absolute top-0 h-full rounded-l-full bg-red-500/80 transition-all duration-300"
              style={{ left: `${meterPct}%`, width: `${50 - meterPct}%` }}
            />
          )}
        </div>
      </div>

      {/* Pressure Index + Window Stats */}
      <div className="mt-3.5 grid grid-cols-2 gap-2.5 text-xs">
        <div className="rounded-lg border border-obsidian-700/70 bg-obsidian-900/60 px-3 py-2">
          <div className="text-[10px] uppercase tracking-wider text-slate-500">Pressure Index</div>
          <div className="mt-0.5 flex items-baseline gap-1.5 tabular-nums">
            <span className="font-mono text-base font-semibold text-white">
              {pulse.pressure_index}
            </span>
            <span className="text-[11px] text-slate-500">/ 100</span>
          </div>
        </div>
        <div className="rounded-lg border border-obsidian-700/70 bg-obsidian-900/60 px-3 py-2">
          <div className="text-[10px] uppercase tracking-wider text-slate-500">
            Last {pulse.window_balls ?? 0} Balls
          </div>
          <div className="mt-0.5 font-mono text-sm font-medium text-slate-200 tabular-nums">
            {pulse.window_runs ?? 0}r · {pulse.window_wickets ?? 0}w · {pulse.window_boundaries ?? 0}b
          </div>
        </div>
      </div>

      {/* Momentum Sparkline */}
      {points.length >= 2 && (
        <div className="mt-3.5 rounded-lg border border-obsidian-700/60 bg-obsidian-950/60 p-2">
          <svg
            viewBox={`0 0 ${width} ${height}`}
            className="h-16 w-full overflow-visible"
            preserveAspectRatio="none"
          >
            <line
              x1="0"
              y1={midY}
              x2={width}
              y2={midY}
              stroke="#212B3B"
              strokeDasharray="3 3"
              strokeWidth="1"
            />
            <polyline
              fill="none"
              stroke={score >= 0 ? '#10B981' : '#EF4444'}
              strokeWidth="2"
              strokeLinejoin="round"
              strokeLinecap="round"
              points={polyline}
            />
          </svg>
          <div className="mt-1 flex items-center justify-between text-[10px] text-slate-500 font-mono">
            <span>Ov {points[0]?.over}</span>
            <span>Momentum Trend</span>
            <span>Ov {points[points.length - 1]?.over}</span>
          </div>
        </div>
      )}

      <p className="mt-2.5 text-[10px] text-slate-500">
        {pulse.disclaimer || 'Deterministic event-based momentum indicator (not a win probability).'}
      </p>
    </div>
  );
};
