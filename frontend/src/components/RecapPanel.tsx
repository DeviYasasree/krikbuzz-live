import React from 'react';
import { Flame, Sparkles, TrendingUp, Users, Zap } from 'lucide-react';
import type { MatchRecap } from '../types';

export const RecapPanel: React.FC<{ recap: MatchRecap | null }> = ({ recap }) => {
  if (!recap) {
    return (
      <div className="broadcast-card p-6 text-center text-sm text-slate-400">
        Loading match recap...
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* Live Highlights & Completed Innings AI Summaries */}
      <div className="broadcast-card p-4">
        <div className="flex items-center gap-2">
          <Sparkles className="h-4 w-4 text-pitch-400" />
          <h3 className="text-sm font-semibold text-white">Smart Match Recap</h3>
        </div>
        <div className="mt-3 space-y-2">
          {recap.live_highlights.length === 0 ? (
            <p className="text-xs text-slate-400">Highlights appear as deliveries are recorded.</p>
          ) : (
            recap.live_highlights.map((h, i) => (
              <div
                key={i}
                className="rounded-lg border border-obsidian-700/70 bg-obsidian-900/60 px-3 py-2 text-xs text-slate-200"
              >
                {h}
              </div>
            ))
          )}
        </div>

        {recap.innings_summaries.length > 0 && (
          <div className="mt-4 space-y-3 border-t border-obsidian-700/70 pt-4">
            {recap.innings_summaries.map((s) => (
              <div
                key={`${s.cycle}-${s.innings}`}
                className="rounded-lg border border-pitch-500/25 bg-pitch-500/5 p-3"
              >
                <div className="flex items-center justify-between text-xs">
                  <span className="font-semibold text-white">
                    Innings {s.innings} Summary — {s.batting_team} ({s.score})
                  </span>
                  <span className="text-[10px] uppercase tracking-wider text-pitch-400">
                    {s.source === 'gemini' ? 'AI Verified' : 'Verified Summary'}
                  </span>
                </div>
                <p className="mt-1.5 text-xs text-slate-300">{s.summary}</p>
                <ul className="mt-2 space-y-1 text-[11px] text-slate-400">
                  {s.highlights.map((hl, idx) => (
                    <li key={idx}>• {hl}</li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        {/* Fall of Wickets */}
        <div className="broadcast-card p-4">
          <div className="flex items-center gap-2">
            <Flame className="h-4 w-4 text-red-400" />
            <h4 className="text-sm font-semibold text-white">Wickets</h4>
          </div>
          {recap.wickets.length === 0 ? (
            <p className="mt-2.5 text-xs text-slate-500">No wickets fallen yet.</p>
          ) : (
            <div className="mt-3 space-y-2">
              {recap.wickets.map((w) => (
                <div
                  key={`${w.seq}`}
                  className="flex items-center justify-between rounded-lg border border-obsidian-700/60 bg-obsidian-900/50 px-3 py-2 text-xs tabular-nums"
                >
                  <div>
                    <div className="font-medium text-white">{w.batter}</div>
                    <div className="text-[11px] text-slate-400">
                      {w.type} b {w.bowler}
                    </div>
                  </div>
                  <div className="text-right font-mono">
                    <div className="font-semibold text-red-300">
                      {w.score}/{w.wicket}
                    </div>
                    <div className="text-[10px] text-slate-500">Ov {w.overs}</div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Partnerships */}
        <div className="broadcast-card p-4">
          <div className="flex items-center gap-2">
            <Users className="h-4 w-4 text-pitch-400" />
            <h4 className="text-sm font-semibold text-white">Top Partnerships</h4>
          </div>
          {recap.partnerships.length === 0 ? (
            <p className="mt-2.5 text-xs text-slate-500">No partnerships recorded yet.</p>
          ) : (
            <div className="mt-3 space-y-2">
              {recap.partnerships.map((p, idx) => (
                <div
                  key={idx}
                  className="flex items-center justify-between rounded-lg border border-obsidian-700/60 bg-obsidian-900/50 px-3 py-2 text-xs tabular-nums"
                >
                  <span className="truncate pr-2 text-slate-200">
                    {p.batters.join(' & ')}
                    {p.active && (
                      <span className="ml-1.5 text-[10px] font-semibold text-pitch-400">*</span>
                    )}
                  </span>
                  <span className="shrink-0 font-mono font-semibold text-white">
                    {p.runs} <span className="text-slate-500">({p.balls})</span>
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Key Overs */}
        <div className="broadcast-card p-4">
          <div className="flex items-center gap-2">
            <Zap className="h-4 w-4 text-amber-400" />
            <h4 className="text-sm font-semibold text-white">Key Overs</h4>
          </div>
          {recap.key_overs.length === 0 ? (
            <p className="mt-2.5 text-xs text-slate-500">Waiting for completed overs.</p>
          ) : (
            <div className="mt-3 space-y-2">
              {recap.key_overs.map((o) => (
                <div
                  key={o.over}
                  className="flex items-center justify-between rounded-lg border border-obsidian-700/60 bg-obsidian-900/50 px-3 py-2 text-xs tabular-nums"
                >
                  <span className="text-slate-200">
                    Over {o.over} <span className="text-slate-500">· {o.bowler}</span>
                  </span>
                  <span className="font-mono font-semibold text-amber-300">{o.runs} runs</span>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Momentum Swings */}
        <div className="broadcast-card p-4">
          <div className="flex items-center gap-2">
            <TrendingUp className="h-4 w-4 text-pitch-400" />
            <h4 className="text-sm font-semibold text-white">Momentum Swings</h4>
          </div>
          {recap.momentum_swings.length === 0 ? (
            <p className="mt-2.5 text-xs text-slate-500">No major swings recorded yet.</p>
          ) : (
            <div className="mt-3 space-y-2">
              {recap.momentum_swings.map((s) => (
                <div
                  key={s.seq}
                  className="flex items-start justify-between gap-2 rounded-lg border border-obsidian-700/60 bg-obsidian-900/50 px-3 py-2 text-xs"
                >
                  <span className="text-slate-300">
                    <span className="font-mono text-slate-500 mr-1.5">Ov {s.over}</span>
                    {s.reason}
                  </span>
                  <span
                    className={`shrink-0 font-mono font-semibold tabular-nums ${
                      s.delta >= 0 ? 'text-pitch-400' : 'text-red-300'
                    }`}
                  >
                    {s.delta >= 0 ? `+${s.delta}` : s.delta}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
