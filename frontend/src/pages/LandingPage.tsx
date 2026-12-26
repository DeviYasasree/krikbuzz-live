import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  ArrowRight,
  MessageSquare,
  RefreshCw,
  Sparkles,
  Target,
} from 'lucide-react';
import { apiRequest } from '../lib/api';
import { useAuth } from '../context/AuthContext';
import type { MatchSummary } from '../types';

export const LandingPage: React.FC = () => {
  const { user } = useAuth();
  const [matches, setMatches] = useState<MatchSummary[]>([]);

  useEffect(() => {
    let active = true;
    const load = () => {
      apiRequest<{ matches: MatchSummary[] }>('/api/matches')
        .then((res) => {
          if (active) setMatches(res.matches);
        })
        .catch(() => {});
    };
    load();
    const timer = window.setInterval(load, 5000);
    return () => {
      active = false;
      window.clearInterval(timer);
    };
  }, []);

  const demo = matches.find((m) => m.match_id === 'demo') || matches[0];

  const features = [
    {
      icon: RefreshCw,
      title: 'Zero-Loss Live Replay',
      desc: 'Sequence-ordered WebSocket engine guarantees reconnecting fans receive every missed delivery before live events resume.',
    },
    {
      icon: Activity,
      title: 'Match Pulse Engine',
      desc: 'Deterministic momentum and pressure analytics computed directly from ball-by-ball events—not guesswork.',
    },
    {
      icon: Target,
      title: 'Over Predictions',
      desc: 'Predict 0–5, 6–10, or 11+ runs before each over locks. Atomic constraints, instant scoring, and live leaderboard.',
    },
    {
      icon: Sparkles,
      title: 'Grounded Match AI',
      desc: 'Ask questions about batters, bowlers, overs, and run rates. Every answer pulls verified stats or honestly declines.',
    },
    {
      icon: MessageSquare,
      title: 'Moderated Fan Zone',
      desc: 'Real-time match chat protected by sliding-window rate limiting and AI moderation with deterministic safety fallback.',
    },
  ];

  return (
    <main className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:py-16">
      <section className="grid gap-10 lg:grid-cols-[1.2fr_0.9fr] lg:items-center">
        <div>
          <div className="inline-flex items-center gap-2 rounded-full border border-pitch-500/30 bg-pitch-500/10 px-3 py-1 text-xs font-medium text-pitch-300">
            <span className="h-1.5 w-1.5 rounded-full bg-red-500 live-dot" />
            Always-on Live Cricket Broadcast
          </div>

          <h1 className="mt-5 font-display text-4xl font-extrabold tracking-tight text-white sm:text-5xl lg:text-[54px] lg:leading-[1.08]">
            Every ball live.
            <br />
            <span className="text-pitch-400">Zero missed moments.</span>
          </h1>

          <p className="mt-5 max-w-xl text-base leading-relaxed text-slate-400">
            Krikbuzz Live is an intelligent, real-time cricket match centre built for Indian fans.
            Follow live T20 action with race-free WebSocket replay, compete on over predictions,
            track momentum with Match Pulse, and ask grounded AI questions about the game.
          </p>

          <div className="mt-8 flex flex-wrap items-center gap-3">
            <Link
              to="/match/demo"
              className="inline-flex items-center gap-2 rounded-lg bg-pitch-600 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-pitch-500"
            >
              Open Live Match Centre
              <ArrowRight className="h-4 w-4" />
            </Link>
            {user ? (
              <Link
                to="/profile"
                className="rounded-lg border border-obsidian-700 bg-obsidian-900 px-5 py-2.5 text-sm font-medium text-slate-200 transition hover:bg-obsidian-850"
              >
                View My Profile
              </Link>
            ) : (
              <>
                <Link
                  to="/signup"
                  className="rounded-lg border border-obsidian-700 bg-obsidian-900 px-5 py-2.5 text-sm font-medium text-slate-200 transition hover:bg-obsidian-850"
                >
                  Create Fan Account
                </Link>
                <Link
                  to="/login"
                  className="px-3 py-2.5 text-sm font-medium text-slate-400 transition hover:text-white"
                >
                  Log in
                </Link>
              </>
            )}
          </div>
        </div>

        {/* Live Featured Match Card */}
        <div className="broadcast-card-elevated overflow-hidden shadow-2xl shadow-black/40">
          <div className="flex items-center justify-between border-b border-obsidian-700/80 bg-obsidian-900 px-5 py-3">
            <span className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-red-400">
              <span className="h-2 w-2 rounded-full bg-red-500 live-dot" />
              Featured Live Match
            </span>
            <span className="font-mono text-[11px] text-slate-500">ID: demo</span>
          </div>

          <div className="p-6">
            {demo ? (
              <>
                <div className="text-xs font-medium text-slate-400">{demo.series || 'Live Demo'}</div>
                <h2 className="mt-1 font-display text-xl font-bold text-white">{demo.title}</h2>
                <p className="mt-0.5 text-xs text-slate-500">{demo.venue}</p>

                <div className="mt-6 flex items-baseline justify-between rounded-xl border border-obsidian-700/70 bg-obsidian-950/70 p-4">
                  <div>
                    <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                      {demo.batting_short} · Innings {demo.current_innings}
                    </div>
                    <div className="mt-1 font-display text-3xl font-extrabold text-white tabular-nums">
                      {demo.runs}/{demo.wickets}
                    </div>
                  </div>
                  <div className="text-right tabular-nums">
                    <div className="font-mono text-lg font-semibold text-slate-200">
                      {demo.overs} ov
                    </div>
                    <div className="text-xs text-pitch-400">CRR {demo.run_rate.toFixed(2)}</div>
                  </div>
                </div>

                <div className="mt-5 flex items-center justify-between text-xs text-slate-400">
                  <span className="font-mono">Seq #{demo.seq}</span>
                  <span>
                    {demo.next_over
                      ? `Over ${demo.next_over} prediction open`
                      : `Over ${demo.current_over} in progress`}
                  </span>
                </div>

                <Link
                  to="/match/demo"
                  className="mt-5 flex w-full items-center justify-center gap-2 rounded-lg border border-pitch-500/40 bg-pitch-500/10 py-2.5 text-sm font-semibold text-pitch-300 transition hover:bg-pitch-500/20"
                >
                  Enter Match Centre
                  <ArrowRight className="h-4 w-4" />
                </Link>
              </>
            ) : (
              <div className="py-12 text-center text-sm text-slate-400">
                Connecting to live demo feed...
              </div>
            )}
          </div>
        </div>
      </section>

      {/* Feature Highlights */}
      <section className="mt-16 border-t border-obsidian-700/60 pt-12">
        <div className="max-w-xl">
          <h2 className="font-display text-2xl font-bold tracking-tight text-white">
            Engineered for broadcast reliability
          </h2>
          <p className="mt-2 text-sm text-slate-400">
            Every visible metric, prediction, and AI response is backed by persisted match records
            and real-time event streaming.
          </p>
        </div>

        <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {features.map((f) => {
            const Icon = f.icon;
            return (
              <div key={f.title} className="broadcast-card p-5 transition hover:border-obsidian-600">
                <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-pitch-500/10 text-pitch-400 ring-1 ring-inset ring-pitch-500/25">
                  <Icon className="h-4.5 w-4.5" />
                </div>
                <h3 className="mt-3.5 text-sm font-semibold text-white">{f.title}</h3>
                <p className="mt-1.5 text-xs leading-relaxed text-slate-400">{f.desc}</p>
              </div>
            );
          })}
        </div>
      </section>
    </main>
  );
};
