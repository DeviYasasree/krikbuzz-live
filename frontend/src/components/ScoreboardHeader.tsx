import React from 'react';
import { Eye, MapPin } from 'lucide-react';
import type { Scoreboard } from '../types';
import type { WsStatus } from '../hooks/useMatchWebSocket';
import { ConnectionBadge } from './ConnectionBadge';
import { BallChip } from './BallChip';

interface ScoreboardHeaderProps {
  scoreboard: Scoreboard;
  wsStatus: WsStatus;
  replayedCount: number;
  viewers: number;
}

export const ScoreboardHeader: React.FC<ScoreboardHeaderProps> = ({
  scoreboard,
  wsStatus,
  replayedCount,
  viewers,
}) => {
  const inn1 = scoreboard.innings[0];
  const inn2 = scoreboard.innings[1];
  const activeInn = scoreboard.innings[scoreboard.innings.length - 1];
  const recentBalls = (scoreboard.recent_balls || []).slice(-10);

  return (
    <section className="broadcast-card overflow-hidden">
      {/* Top Broadcast Meta Strip */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-obsidian-700/70 bg-obsidian-900/70 px-4 py-2.5 sm:px-6">
        <div className="flex flex-wrap items-center gap-3 text-xs text-slate-400">
          <span className="inline-flex items-center gap-1.5 font-semibold uppercase tracking-wider text-red-400">
            <span className="h-2 w-2 rounded-full bg-red-500 live-dot" />
            {scoreboard.status === 'live' ? 'Live' : 'Final'}
          </span>
          <span className="text-obsidian-700">•</span>
          <span className="font-medium text-slate-200">{scoreboard.title}</span>
          <span className="hidden items-center gap-1 sm:inline-flex">
            <MapPin className="h-3 w-3" />
            {scoreboard.venue}
          </span>
        </div>

        <div className="flex items-center gap-2.5">
          {viewers > 0 && (
            <span
              className="inline-flex items-center gap-1 rounded-full bg-obsidian-850 px-2.5 py-1 text-xs font-medium text-slate-300 ring-1 ring-inset ring-obsidian-700 tabular-nums"
              title="Live connected WebSocket clients"
            >
              <Eye className="h-3 w-3 text-slate-400" />
              {viewers} watching
            </span>
          )}
          <ConnectionBadge status={wsStatus} replayedCount={replayedCount} />
        </div>
      </div>

      {/* Main Scoreline */}
      <div className="grid gap-6 p-4 sm:p-6 lg:grid-cols-[1.4fr_1fr] lg:items-center">
        <div>
          <div className="flex flex-wrap items-baseline gap-x-4 gap-y-1">
            <span className="font-display text-lg font-bold tracking-tight text-slate-200 sm:text-xl">
              {scoreboard.batting_team}
            </span>
            <span className="rounded bg-obsidian-800 px-2 py-0.5 text-[11px] font-semibold uppercase tracking-wide text-slate-400">
              Innings {scoreboard.current_innings}
            </span>
          </div>

          <div className="mt-2 flex flex-wrap items-baseline gap-4">
            <div className="font-display text-4xl font-extrabold tracking-tight text-white tabular-nums sm:text-5xl">
              {scoreboard.runs}
              <span className="text-slate-500">/</span>
              {scoreboard.wickets}
            </div>
            <div className="text-lg font-medium text-slate-300 tabular-nums sm:text-xl">
              ({scoreboard.overs}{' '}
              <span className="text-sm text-slate-500">/ {scoreboard.max_overs} ov</span>)
            </div>
          </div>

          {/* Secondary Innings / Target Line */}
          <div className="mt-3 flex flex-wrap items-center gap-x-5 gap-y-1.5 text-sm">
            <span className="text-slate-400 tabular-nums">
              CRR <strong className="font-semibold text-white">{scoreboard.run_rate.toFixed(2)}</strong>
            </span>
            {scoreboard.target !== null && (
              <>
                <span className="text-slate-400 tabular-nums">
                  Target <strong className="font-semibold text-white">{scoreboard.target}</strong>
                </span>
                <span className="text-slate-400 tabular-nums">
                  RRR{' '}
                  <strong className="font-semibold text-amber-300">
                    {scoreboard.required_run_rate !== null
                      ? scoreboard.required_run_rate.toFixed(2)
                      : '—'}
                  </strong>
                </span>
                <span className="font-medium text-pitch-400 tabular-nums">
                  Need {scoreboard.runs_needed} off {scoreboard.balls_remaining} balls
                </span>
              </>
            )}
            {scoreboard.result_text && (
              <span className="rounded bg-pitch-500/15 px-2.5 py-0.5 text-xs font-semibold text-pitch-400">
                {scoreboard.result_text}
              </span>
            )}
          </div>

          {inn2 && inn1 && (
            <div className="mt-2 text-xs text-slate-400 tabular-nums">
              {inn1.batting_short}: {inn1.runs}/{inn1.wickets} ({inn1.overs} ov)
            </div>
          )}
        </div>

        {/* Active Crease Summary */}
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-1 xl:grid-cols-2">
          <div className="rounded-lg border border-obsidian-700/70 bg-obsidian-900/60 p-3">
            <div className="mb-2 text-[10px] font-semibold uppercase tracking-wider text-slate-500">
              At The Crease
            </div>
            <div className="space-y-1.5">
              {(activeInn?.active_batters || []).map((b) => {
                const isStriker = b.name === scoreboard.striker;
                return (
                  <div key={b.name} className="flex items-center justify-between text-xs">
                    <span className={`truncate pr-2 ${isStriker ? 'font-semibold text-white' : 'text-slate-300'}`}>
                      {b.name}
                      {isStriker && <span className="ml-1 text-pitch-400">*</span>}
                    </span>
                    <span className="shrink-0 font-mono tabular-nums text-slate-200">
                      {b.runs}
                      <span className="text-slate-500">({b.balls})</span>
                    </span>
                  </div>
                );
              })}
            </div>
          </div>

          <div className="rounded-lg border border-obsidian-700/70 bg-obsidian-900/60 p-3">
            <div className="mb-2 text-[10px] font-semibold uppercase tracking-wider text-slate-500">
              Current Bowler
            </div>
            <div className="flex items-center justify-between text-xs">
              <span className="truncate pr-2 font-semibold text-white">
                {scoreboard.current_bowler}
              </span>
              <span className="shrink-0 font-mono tabular-nums text-slate-200">
                {scoreboard.current_bowler_stats?.wickets ?? 0}/
                {scoreboard.current_bowler_stats?.runs ?? 0}{' '}
                <span className="text-slate-500">({scoreboard.current_bowler_stats?.overs ?? '0.0'})</span>
              </span>
            </div>
            <div className="mt-2 flex items-center justify-between text-[11px] text-slate-400 tabular-nums">
              <span>Econ {scoreboard.current_bowler_stats?.economy?.toFixed(2) ?? '0.00'}</span>
              <span>
                Pship {scoreboard.current_partnership?.runs ?? 0}({scoreboard.current_partnership?.balls ?? 0})
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Recent Deliveries Ribbon */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-t border-obsidian-700/70 bg-obsidian-900/40 px-4 py-2.5 sm:px-6">
        <div className="flex flex-wrap items-center gap-2">
          <span className="mr-1 text-[10px] font-semibold uppercase tracking-wider text-slate-500">
            Recent
          </span>
          {recentBalls.length === 0 ? (
            <span className="text-xs text-slate-500">Waiting for first delivery...</span>
          ) : (
            recentBalls.map((b) => (
              <BallChip
                key={b.seq}
                label={b.label}
                isWicket={b.is_wicket}
                runsBat={b.runs_bat}
                size="sm"
              />
            ))
          )}
        </div>
        <div className="flex items-center gap-3 text-[11px] text-slate-500 font-mono tabular-nums">
          <span>4s: <strong className="text-slate-300">{scoreboard.fours}</strong></span>
          <span>6s: <strong className="text-slate-300">{scoreboard.sixes}</strong></span>
          <span>Seq #{scoreboard.seq}</span>
        </div>
      </div>
    </section>
  );
};
