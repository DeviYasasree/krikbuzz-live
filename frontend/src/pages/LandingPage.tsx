import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  ArrowRight,
  MessageSquare,
  RefreshCw,
  Sparkles,
  Target,
  Trophy,
} from 'lucide-react';
import { apiRequest } from '../lib/api';
import { useAuth } from '../context/AuthContext';
import { TeamCrest } from '../components/CricketIcons';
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
      title: 'Zero-Loss Ball Replay',
      desc: 'Sequence-ordered WebSocket engine catches every missed delivery before resuming live action.',
    },
    {
      icon: Activity,
      title: 'Match Pulse Engine',
      desc: 'Deterministic momentum & pressure gauge driven directly by wickets, dots, and boundaries.',
    },
    {
      icon: Target,
      title: 'Over Predictions',
      desc: 'Call 0–5, 6–10, or 11+ runs before each over locks and score live points on the board.',
    },
    {
      icon: Sparkles,
      title: 'Grounded Match AI',
      desc: 'Ask about top scorers, run rate, or last over—strictly verified from stored match data.',
    },
    {
      icon: MessageSquare,
      title: 'Moderated Fan Zone',
      desc: 'Real-time stadium chat protected by rate limits and AI + deterministic safety moderation.',
    },
  ];

  return (
    <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:py-8">
      {/* Cinematic Stadium Hero Banner */}
      <section className="relative overflow-hidden rounded-2xl border border-emerald-800/60 shadow-2xl shadow-black/60">
        <img
          src="/images/hero-stadium.jpg"
          alt="Cricket helmet, bat, and red leather ball on stadium turf"
          className="absolute inset-0 h-full w-full object-cover object-center"
        />
        <div className="absolute inset-0 bg-gradient-to-r from-[#060a08]/95 via-[#060a08]/82 to-[#060a08]/58" />
        <div className="absolute inset-0 bg-gradient-to-t from-[#060a08]/90 via-transparent to-[#060a08]/40" />

        <div className="relative grid gap-8 p-6 sm:p-10 lg:grid-cols-[1.15fr_0.9fr] lg:items-center lg:p-12">
          <div>
            <div className="inline-flex items-center gap-2 rounded-full border border-amber-400/35 bg-black/45 px-3 py-1 text-xs font-semibold text-amber-200 backdrop-blur-sm">
              <span className="h-2 w-2 rounded-full bg-red-500 live-dot" />
              Live T20 Broadcast · Wankhede Stadium
            </div>

            <h1 className="mt-5 font-display text-4xl font-extrabold tracking-tight text-white drop-shadow sm:text-5xl lg:text-[54px] lg:leading-[1.06]">
              Feel every delivery.
              <br />
              <span className="text-emerald-400">Live from the crease.</span>
            </h1>

            <p className="mt-4 max-w-xl text-sm leading-relaxed text-slate-200 sm:text-base">
              Built for passionate Indian cricket fans. Experience real-time ball-by-ball updates
              with zero-loss WebSocket replay, Match Pulse momentum analytics, next-over
              predictions, moderated fan chat, and grounded match AI.
            </p>

            <div className="mt-7 flex flex-wrap items-center gap-3">
              <Link
                to="/match/demo"
                className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-emerald-600 to-pitch-500 px-5 py-3 text-sm font-bold text-white shadow-lg shadow-emerald-950/60 transition hover:from-emerald-500 hover:to-pitch-400"
              >
                Watch Live Match Centre
                <ArrowRight className="h-4 w-4" />
              </Link>
              {user ? (
                <Link
                  to="/profile"
                  className="rounded-xl border border-white/20 bg-black/40 px-5 py-3 text-sm font-semibold text-white backdrop-blur-sm transition hover:bg-black/60"
                >
                  My Scorecard
                </Link>
              ) : (
                <>
                  <Link
                    to="/signup"
                    className="rounded-xl border border-white/20 bg-black/40 px-5 py-3 text-sm font-semibold text-white backdrop-blur-sm transition hover:bg-black/60"
                  >
                    Join as a Fan
                  </Link>
                  <Link
                    to="/login"
                    className="px-3 py-3 text-sm font-semibold text-slate-200 transition hover:text-white"
                  >
                    Log in
                  </Link>
                </>
              )}
            </div>
          </div>

          {/* Live Featured Match Scoreboard Card */}
          <div className="overflow-hidden rounded-2xl border border-emerald-500/35 bg-[#070e0b]/88 shadow-2xl shadow-black/70 backdrop-blur-md">
            <div className="flex items-center justify-between border-b border-emerald-800/60 bg-emerald-950/60 px-5 py-3">
              <span className="inline-flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-red-400">
                <span className="h-2 w-2 rounded-full bg-red-500 live-dot" />
                Live Match
              </span>
              <span className="font-mono text-[11px] text-emerald-300/80">ID: demo</span>
            </div>

            <div className="p-5 sm:p-6">
              {demo ? (
                <>
                  <div className="flex items-center justify-between gap-3">
                    <div className="flex items-center gap-2.5">
                      <TeamCrest shortName="MUM" size="md" />
                      <div>
                        <div className="font-display text-sm font-bold text-white">MUM</div>
                        <div className="text-[10px] text-slate-400">Mavericks</div>
                      </div>
                    </div>
                    <span className="rounded-full border border-amber-400/30 bg-amber-500/10 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-widest text-amber-300">
                      VS
                    </span>
                    <div className="flex items-center gap-2.5 text-right">
                      <div>
                        <div className="font-display text-sm font-bold text-white">BLR</div>
                        <div className="text-[10px] text-slate-400">Challengers</div>
                      </div>
                      <TeamCrest shortName="BLR" size="md" />
                    </div>
                  </div>

                  <div className="mt-5 flex items-baseline justify-between rounded-xl border border-emerald-800/50 bg-[#050907]/85 p-4 turf-stripes">
                    <div>
                      <div className="text-[11px] font-semibold uppercase tracking-wider text-emerald-400">
                        {demo.batting_short} · Innings {demo.current_innings}
                      </div>
                      <div className="mt-1 font-display text-3xl font-extrabold text-white tabular-nums">
                        {demo.runs}
                        <span className="text-slate-500">/</span>
                        {demo.wickets}
                      </div>
                    </div>
                    <div className="text-right tabular-nums">
                      <div className="font-mono text-lg font-semibold text-slate-100">
                        {demo.overs} ov
                      </div>
                      <div className="text-xs font-medium text-amber-300">
                        CRR {demo.run_rate.toFixed(2)}
                      </div>
                    </div>
                  </div>

                  <div className="mt-4 flex items-center justify-between text-xs text-slate-400">
                    <span className="font-mono">Ball Seq #{demo.seq}</span>
                    <span className="text-emerald-300">
                      {demo.next_over
                        ? `Over ${demo.next_over} prediction open`
                        : `Over ${demo.current_over} in progress`}
                    </span>
                  </div>

                  <Link
                    to="/match/demo"
                    className="mt-5 flex w-full items-center justify-center gap-2 rounded-xl bg-emerald-500/15 py-2.5 text-sm font-bold text-emerald-300 ring-1 ring-inset ring-emerald-500/40 transition hover:bg-emerald-500/25"
                  >
                    Enter Match Centre
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                </>
              ) : (
                <div className="py-12 text-center text-sm text-slate-400">
                  Tuning in to live stadium feed...
                </div>
              )}
            </div>
          </div>
        </div>
      </section>

      {/* Cricket Visual Showcase Cards using User-Uploaded Artwork */}
      <section className="mt-8 grid gap-5 md:grid-cols-2">
        <Link
          to="/match/demo"
          className="group relative flex min-h-[210px] items-end overflow-hidden rounded-2xl border border-emerald-800/60 shadow-xl transition hover:border-emerald-500/60"
        >
          <img
            src="/images/cricket-kit.jpg"
            alt="Cricket bat, helmet, pads, and gloves on ground at sunset"
            className="absolute inset-0 h-full w-full object-cover object-center transition duration-500 group-hover:scale-105"
          />
          <div className="absolute inset-0 bg-gradient-to-t from-[#060a08] via-[#060a08]/55 to-transparent" />
          <div className="relative p-6">
            <span className="inline-flex items-center gap-1.5 rounded bg-emerald-500/20 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-emerald-300 ring-1 ring-inset ring-emerald-400/30">
              Match Day Live
            </span>
            <h2 className="mt-2 font-display text-xl font-bold text-white">
              Ball-by-Ball Action &amp; Match Pulse
            </h2>
            <p className="mt-1 max-w-md text-xs text-slate-300">
              Track every boundary, wicket, and momentum swing live with zero dropped deliveries on
              reconnect.
            </p>
          </div>
        </Link>

        <Link
          to="/match/demo"
          className="group relative flex min-h-[210px] items-center justify-between gap-4 overflow-hidden rounded-2xl border border-amber-500/35 bg-gradient-to-br from-[#0e1511] via-[#121610] to-[#1a1408] p-6 shadow-xl transition hover:border-amber-400/60"
        >
          <div className="max-w-sm">
            <span className="inline-flex items-center gap-1.5 rounded bg-amber-500/15 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-amber-300 ring-1 ring-inset ring-amber-400/30">
              <Trophy className="h-3 w-3" />
              Fan Championship
            </span>
            <h2 className="mt-2.5 font-display text-xl font-bold text-white">
              Predict Overs. Top the Leaderboard.
            </h2>
            <p className="mt-1.5 text-xs leading-relaxed text-slate-300">
              Earn +10 pts for exact over calls, +3 for adjacent buckets, and bonus Cricket IQ
              points after every completed over.
            </p>
          </div>
          <div className="relative hidden h-40 w-40 shrink-0 overflow-hidden rounded-2xl bg-white p-2 shadow-lg shadow-black/50 ring-2 ring-amber-400/40 sm:block">
            <img
              src="/images/trophy.jpg"
              alt="Championship cricket trophy with crossed bats and red leather ball"
              className="h-full w-full object-contain transition duration-500 group-hover:scale-105"
            />
          </div>
        </Link>
      </section>

      {/* Feature Highlights */}
      <section className="mt-10">
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
          {features.map((f) => {
            const Icon = f.icon;
            return (
              <div
                key={f.title}
                className="broadcast-card p-4 transition hover:border-emerald-600/60"
              >
                <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-emerald-500/12 text-emerald-400 ring-1 ring-inset ring-emerald-500/25">
                  <Icon className="h-4.5 w-4.5" />
                </div>
                <h3 className="mt-3 text-sm font-semibold text-white">{f.title}</h3>
                <p className="mt-1 text-xs leading-relaxed text-slate-400">{f.desc}</p>
              </div>
            );
          })}
        </div>
      </section>
    </main>
  );
};
