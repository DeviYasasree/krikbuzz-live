import React from 'react';
import { Eye, MapPin } from 'lucide-react';
import type { Scoreboard } from '../types';
import type { WsStatus } from '../hooks/useMatchWebSocket';
import { ConnectionBadge } from './ConnectionBadge';
import { BallChip } from './BallChip';
import { TeamCrest } from './CricketIcons';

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
  const legalInCurrentOver = scoreboard.balls_in_current_over || 0;

  return (
    <section className="relative overflow-hidden rounded-2xl border border-emerald-800/70 shadow-2xl shadow-black/60">
      {/* Subtle Stadium Backdrop */}
      <img
        src="/images/hero-stadium.jpg"
        alt=""
        aria-hidden="true"
        className="absolute inset-0 h-full w-full object-cover object-center opacity-35"
      />
      <div className="absolute inset-0 bg-gradient-to-r from-[#060a08]/95 via-[#07110d]/90 to-[#060a08]/92" />

      <div className="relative">
        {/* Top Broadcast Meta Strip */}
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-emerald-800/50 bg-black/35 px-4 py-2.5 backdrop-blur-sm sm:px-6">
          <div className="flex flex-wrap items-center gap-3 text-xs text-slate-300">
            <span className="inline-flex items-center gap-1.5 rounded bg-red-600/20 px-2 py-0.5 font-bold uppercase tracking-wider text-red-400 ring-1 ring-inset ring-red-500/30">
              <span className="h-1.5 w-1.5 rounded-full bg-red-500 live-dot" />
              {scoreboard.status === 'live' ? 'Live' : 'Final'}
            </span>
            <span className="font-semibold text-white">{scoreboard.title}</span>
            <span className="hidden items-center gap-1 text-slate-400 sm:inline-flex">
              <MapPin className="h-3 w-3 text-emerald-400" />
              {scoreboard.venue}
            </span>
          </div>

          <div className="flex items-center gap-2.5">
            {viewers > 0 && (
              <span
                className="inline-flex items-center gap-1 rounded-full bg-black/45 px-2.5 py-1 text-xs font-medium text-slate-200 ring-1 ring-inset ring-emerald-700/50 tabular-nums"
                title="Live connected WebSocket clients"
              >
                <Eye className="h-3 w-3 text-emerald-400" />
                {viewers} watching
              </span>
            )}
            <ConnectionBadge status={wsStatus} replayedCount={replayedCount} />
          </div>
        </div>

        {/* Main Scoreline */}
        <div className="grid gap-6 p-4 sm:p-6 lg:grid-cols-[1.4fr_1fr] lg:items-center">
          <div>
            <div className="flex flex-wrap items-center gap-3">
              <TeamCrest shortName={scoreboard.batting_short} size="lg" />
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-display text-lg font-bold tracking-tight text-white sm:text-xl">
                    {scoreboard.batting_team}
                  </span>
                  <span className="rounded bg-emerald-500/15 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-emerald-300 ring-1 ring-inset ring-emerald-500/30">
                    Innings {scoreboard.current_innings}
                  </span>
                </div>
                <div className="mt-1 flex flex-wrap items-baseline gap-3">
                  <div className="font-display text-4xl font-extrabold tracking-tight text-white tabular-nums drop-shadow sm:text-5xl">
                    {scoreboard.runs}
                    <span className="text-emerald-500/60">/</span>
                    {scoreboard.wickets}
                  </div>
                  <div className="text-lg font-semibold text-amber-200 tabular-nums sm:text-xl">
                    ({scoreboard.overs}{' '}
                    <span className="text-sm font-normal text-slate-400">
                      / {scoreboard.max_overs} ov
                    </span>
                    )
                  </div>
                </div>
              </div>
            </div>

            {/* Secondary Rates & Target Line */}
            <div className="mt-4 flex flex-wrap items-center gap-x-5 gap-y-1.5 text-sm">
              <span className="text-slate-300 tabular-nums">
                CRR <strong className="font-bold text-emerald-400">{scoreboard.run_rate.toFixed(2)}</strong>
              </span>
              {scoreboard.target !== null && (
                <>
                  <span className="text-slate-300 tabular-nums">
                    Target <strong className="font-bold text-white">{scoreboard.target}</strong>
                  </span>
                  <span className="text-slate-300 tabular-nums">
                    RRR{' '}
                    <strong className="font-bold text-amber-300">
                      {scoreboard.required_run_rate !== null
                        ? scoreboard.required_run_rate.toFixed(2)
                        : '—'}
                    </strong>
                  </span>
                  <span className="rounded bg-emerald-500/15 px-2 py-0.5 text-xs font-semibold text-emerald-300 tabular-nums">
                    Need {scoreboard.runs_needed} off {scoreboard.balls_remaining} balls
                  </span>
                </>
              )}
              {scoreboard.result_text && (
                <span className="rounded bg-amber-500/20 px-2.5 py-0.5 text-xs font-bold text-amber-300 ring-1 ring-inset ring-amber-400/40">
                  {scoreboard.result_text}
                </span>
              )}
            </div>

            {/* 6-Ball Current Over Tracker */}
            <div className="mt-4 flex flex-wrap items-center gap-3">
              <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400">
                Over {scoreboard.current_over} Progress
              </span>
              <div className="flex items-center gap-1.5">
                {[1, 2, 3, 4, 5, 6].map((slot) => (
                  <span
                    key={slot}
                    className={`h-2.5 w-2.5 rounded-full border transition ${
                      slot <= legalInCurrentOver
                        ? 'border-red-300 bg-red-500 shadow-sm shadow-red-500/50'
                        : 'border-emerald-700/70 bg-black/40'
                    }`}
                  />
                ))}
              </div>
              {inn2 && inn1 && (
                <span className="ml-2 text-xs text-slate-400 tabular-nums">
                  {inn1.batting_short}: {inn1.runs}/{inn1.wickets} ({inn1.overs})
                </span>
              )}
            </div>
          </div>

          {/* Active Crease Summary */}
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-1 xl:grid-cols-2">
            <div className="rounded-xl border border-emerald-800/60 bg-black/45 p-3.5 backdrop-blur-sm">
              <div className="mb-2 text-[10px] font-bold uppercase tracking-wider text-emerald-400">
                At The Crease
              </div>
              <div className="space-y-1.5">
                {(activeInn?.active_batters || []).map((b) => {
                  const isStriker = b.name === scoreboard.striker;
                  return (
                    <div key={b.name} className="flex items-center justify-between text-xs">
                      <span
                        className={`truncate pr-2 ${
                          isStriker ? 'font-bold text-white' : 'text-slate-300'
                        }`}
                      >
                        {b.name}
                        {isStriker && <span className="ml-1 text-amber-400">●</span>}
                      </span>
                      <span className="shrink-0 font-mono tabular-nums text-slate-100">
                        {b.runs}
                        <span className="text-slate-400">({b.balls})</span>
                      </span>
                    </div>
                  );
                })}
              </div>
            </div>

            <div className="rounded-xl border border-emerald-800/60 bg-black/45 p-3.5 backdrop-blur-sm">
              <div className="mb-2 text-[10px] font-bold uppercase tracking-wider text-amber-400">
                Current Bowler
              </div>
              <div className="flex items-center justify-between text-xs">
                <span className="truncate pr-2 font-bold text-white">
                  {scoreboard.current_bowler}
                </span>
                <span className="shrink-0 font-mono tabular-nums text-slate-100">
                  {scoreboard.current_bowler_stats?.wickets ?? 0}/
                  {scoreboard.current_bowler_stats?.runs ?? 0}{' '}
                  <span className="text-slate-400">
                    ({scoreboard.current_bowler_stats?.overs ?? '0.0'})
                  </span>
                </span>
              </div>
              <div className="mt-2 flex items-center justify-between text-[11px] text-slate-400 tabular-nums">
                <span>Econ {scoreboard.current_bowler_stats?.economy?.toFixed(2) ?? '0.00'}</span>
                <span>
                  Pship {scoreboard.current_partnership?.runs ?? 0}(
                  {scoreboard.current_partnership?.balls ?? 0})
                </span>
              </div>
            </div>
          </div>
        </div>

        {/* Recent Deliveries Ribbon */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-emerald-800/50 bg-black/40 px-4 py-2.5 backdrop-blur-sm sm:px-6">
          <div className="flex flex-wrap items-center gap-2">
            <span className="mr-1 text-[10px] font-bold uppercase tracking-wider text-emerald-400">
              Recent Balls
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
          <div className="flex items-center gap-3 text-[11px] text-slate-400 font-mono tabular-nums">
            <span>
              4s: <strong className="text-emerald-300">{scoreboard.fours}</strong>
            </span>
            <span>
              6s: <strong className="text-amber-300">{scoreboard.sixes}</strong>
            </span>
            <span>Seq #{scoreboard.seq}</span>
          </div>
        </div>
      </div>
    </section>
  );
};
