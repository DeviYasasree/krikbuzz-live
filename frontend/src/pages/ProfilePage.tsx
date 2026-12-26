import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Brain, Award, Shield, Target, Trophy } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { apiRequest } from '../lib/api';
import type { PredictionRecord } from '../types';

interface ProfileResponse {
  user: { id: string; name: string; email: string; role: string; created_at?: string };
  stats: {
    total_points: number;
    total_predictions: number;
    scored_predictions: number;
    exact_hits: number;
    adjacent_hits: number;
    accuracy: number;
    iq_points: number;
    iq_answered: number;
    iq_correct: number;
    matches_participated: string[];
    matches_count: number;
  };
  predictions: PredictionRecord[];
}

export const ProfilePage: React.FC = () => {
  const { user, loading: authLoading } = useAuth();
  const [profile, setProfile] = useState<ProfileResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!user) return;
    apiRequest<ProfileResponse>('/api/profile/me')
      .then((res) => setProfile(res))
      .catch((err) => setError(err instanceof Error ? err.message : 'Failed to load profile.'));
  }, [user]);

  if (authLoading) {
    return (
      <main className="mx-auto max-w-5xl px-4 py-12 text-center text-sm text-slate-400">
        Loading profile...
      </main>
    );
  }

  if (!user) {
    return (
      <main className="mx-auto max-w-md px-4 py-16 text-center">
        <div className="broadcast-card p-8">
          <h1 className="font-display text-xl font-bold text-white">Sign in required</h1>
          <p className="mt-2 text-sm text-slate-400">
            Log in to view your prediction history, points, and Cricket IQ stats.
          </p>
          <Link
            to="/login"
            className="mt-5 inline-flex rounded-lg bg-pitch-600 px-5 py-2 text-sm font-semibold text-white hover:bg-pitch-500"
          >
            Go to Login
          </Link>
        </div>
      </main>
    );
  }

  const stats = profile?.stats;

  return (
    <main className="mx-auto max-w-5xl space-y-6 px-4 py-8 sm:px-6">
      <div className="relative overflow-hidden rounded-2xl border border-emerald-800/70 p-6 shadow-xl">
        <img
          src="/images/hero-stadium.jpg"
          alt=""
          aria-hidden="true"
          className="absolute inset-0 h-full w-full object-cover object-center opacity-30"
        />
        <div className="absolute inset-0 bg-gradient-to-r from-[#060a08]/95 via-[#07110d]/85 to-[#060a08]/90" />
        <div className="relative flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-4">
            <div className="h-14 w-14 overflow-hidden rounded-2xl bg-white p-1 ring-2 ring-amber-400/50 shadow-lg">
              <img
                src="/images/trophy.jpg"
                alt="Fan trophy emblem"
                className="h-full w-full object-contain"
              />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="font-display text-xl font-bold text-white">{user.name}</h1>
                {user.role === 'admin' && (
                  <span className="inline-flex items-center gap-1 rounded bg-amber-500/15 px-2 py-0.5 text-[10px] font-semibold uppercase text-amber-300">
                    <Shield className="h-3 w-3" />
                    Admin
                  </span>
                )}
              </div>
              <p className="text-xs text-slate-300">{user.email}</p>
            </div>
          </div>
          <Link
            to="/match/demo"
            className="rounded-xl bg-gradient-to-r from-emerald-600 to-pitch-500 px-4 py-2 text-xs font-bold text-white shadow hover:from-emerald-500 hover:to-pitch-400"
          >
            Back to Match Centre
          </Link>
        </div>
      </div>

      {error && (
        <div className="broadcast-card border-red-500/30 p-4 text-xs text-red-300">{error}</div>
      )}

      {stats && (
        <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
          <div className="broadcast-card p-4">
            <div className="flex items-center gap-1.5 text-xs text-slate-400">
              <Trophy className="h-3.5 w-3.5 text-pitch-400" />
              Prediction Points
            </div>
            <div className="mt-2 font-display text-2xl font-bold text-white tabular-nums">
              {stats.total_points}
            </div>
          </div>
          <div className="broadcast-card p-4">
            <div className="flex items-center gap-1.5 text-xs text-slate-400">
              <Target className="h-3.5 w-3.5 text-pitch-400" />
              Accuracy
            </div>
            <div className="mt-2 font-display text-2xl font-bold text-white tabular-nums">
              {stats.accuracy.toFixed(1)}%
            </div>
            <div className="text-[11px] text-slate-500 tabular-nums">
              {stats.exact_hits} exact / {stats.scored_predictions} scored
            </div>
          </div>
          <div className="broadcast-card p-4">
            <div className="flex items-center gap-1.5 text-xs text-slate-400">
              <Brain className="h-3.5 w-3.5 text-pitch-400" />
              Cricket IQ Pts
            </div>
            <div className="mt-2 font-display text-2xl font-bold text-white tabular-nums">
              {stats.iq_points}
            </div>
            <div className="text-[11px] text-slate-500 tabular-nums">
              {stats.iq_correct}/{stats.iq_answered} correct
            </div>
          </div>
          <div className="broadcast-card p-4">
            <div className="flex items-center gap-1.5 text-xs text-slate-400">
              <Award className="h-3.5 w-3.5 text-pitch-400" />
              Matches Joined
            </div>
            <div className="mt-2 font-display text-2xl font-bold text-white tabular-nums">
              {stats.matches_count}
            </div>
          </div>
        </div>
      )}

      <div className="broadcast-card overflow-hidden">
        <div className="border-b border-obsidian-700/70 px-4 py-3 text-sm font-semibold text-white">
          Prediction History
        </div>
        {!profile || profile.predictions.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-400">
            You haven&apos;t made any over predictions yet. Head to the Match Centre to start!
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-obsidian-700/60 bg-obsidian-900/60 text-[10px] uppercase tracking-wider text-slate-500">
                <tr>
                  <th className="px-4 py-2.5">Match</th>
                  <th className="px-4 py-2.5">Over</th>
                  <th className="px-4 py-2.5">Pick</th>
                  <th className="px-4 py-2.5">Actual</th>
                  <th className="px-4 py-2.5">Outcome</th>
                  <th className="px-4 py-2.5 text-right">Points</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-obsidian-700/40 tabular-nums">
                {profile.predictions.map((p) => (
                  <tr key={p.id} className="hover:bg-obsidian-900/40">
                    <td className="px-4 py-2.5 font-mono text-slate-300">{p.match_id}</td>
                    <td className="px-4 py-2.5 font-mono text-slate-200">
                      I{p.innings} · Ov {p.over}
                    </td>
                    <td className="px-4 py-2.5 font-mono font-semibold text-white">{p.bucket}</td>
                    <td className="px-4 py-2.5 font-mono text-slate-300">
                      {p.status === 'scored' ? `${p.actual_runs} (${p.actual_bucket})` : '—'}
                    </td>
                    <td className="px-4 py-2.5 capitalize text-slate-300">
                      {p.status === 'pending' ? 'Pending' : p.outcome}
                    </td>
                    <td className="px-4 py-2.5 text-right font-mono font-semibold text-pitch-400">
                      {p.status === 'scored' ? `+${p.points}` : '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </main>
  );
};
