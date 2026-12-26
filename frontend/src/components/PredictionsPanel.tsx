import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { CheckCircle2, Clock, Lock, Target } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { apiRequest } from '../lib/api';
import type { PredictionBucket, PredictionRecord, Scoreboard } from '../types';

const BUCKETS: { value: PredictionBucket; label: string; hint: string }[] = [
  { value: '0-5', label: '0–5', hint: 'Tight over' },
  { value: '6-10', label: '6–10', hint: 'Steady over' },
  { value: '11+', label: '11+', hint: 'Big over' },
];

interface PredictionsPanelProps {
  matchId: string;
  scoreboard: Scoreboard;
  myPredictions: PredictionRecord[];
  onSubmitted: () => void;
  compact?: boolean;
}

export const PredictionsPanel: React.FC<PredictionsPanelProps> = ({
  matchId,
  scoreboard,
  myPredictions,
  onSubmitted,
  compact = false,
}) => {
  const { user } = useAuth();
  const [selected, setSelected] = useState<PredictionBucket | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [feedback, setFeedback] = useState<{ type: 'ok' | 'err'; text: string } | null>(null);

  const target = scoreboard.prediction_target;
  const existingForTarget = target
    ? myPredictions.find(
        (p) =>
          p.cycle === target.cycle &&
          p.innings === target.innings &&
          p.over === target.over
      )
    : undefined;

  const handleSubmit = async (bucket: PredictionBucket) => {
    if (!target || !user || submitting) return;
    setSubmitting(true);
    setFeedback(null);
    setSelected(bucket);
    try {
      await apiRequest(`/api/matches/${matchId}/predictions`, {
        method: 'POST',
        body: JSON.stringify({
          innings: target.innings,
          over: target.over,
          bucket,
        }),
      });
      setFeedback({
        type: 'ok',
        text: `Locked in "${bucket}" for Innings ${target.innings}, Over ${target.over}.`,
      });
      onSubmitted();
    } catch (err) {
      setFeedback({
        type: 'err',
        text: err instanceof Error ? err.message : 'Could not submit prediction.',
      });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-4">
      <div className="broadcast-card p-4">
        <div className="flex items-start justify-between gap-2">
          <div>
            <div className="flex items-center gap-2">
              <Target className="h-4 w-4 text-pitch-400" />
              <h3 className="text-sm font-semibold text-white">Predict Next Over</h3>
            </div>
            <p className="mt-1 text-xs text-slate-400">
              Exact bucket: <strong className="text-pitch-400">+10 pts</strong> · Adjacent:{' '}
              <strong className="text-amber-300">+3 pts</strong>
            </p>
          </div>
          {target && (
            <span className="inline-flex items-center gap-1 rounded-full bg-obsidian-800 px-2.5 py-1 text-[11px] font-medium text-slate-200 ring-1 ring-inset ring-obsidian-700 tabular-nums">
              <Clock className="h-3 w-3 text-amber-400" />
              Locks in {scoreboard.balls_until_lock} ball{scoreboard.balls_until_lock === 1 ? '' : 's'}
            </span>
          )}
        </div>

        {!target ? (
          <div className="mt-4 flex items-center gap-2 rounded-lg border border-obsidian-700 bg-obsidian-900/60 px-3 py-2.5 text-xs text-slate-400">
            <Lock className="h-3.5 w-3.5" />
            Final over in progress or innings complete. Next prediction opens shortly.
          </div>
        ) : !user ? (
          <div className="mt-4 rounded-lg border border-obsidian-700 bg-obsidian-900/60 p-3 text-center">
            <p className="text-xs text-slate-300">
              Predict runs for <strong className="text-white">Innings {target.innings}, Over {target.over}</strong>
            </p>
            <div className="mt-2.5 flex justify-center gap-2">
              <Link
                to="/login"
                className="rounded-lg bg-pitch-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-pitch-500"
              >
                Log in to predict
              </Link>
              <Link
                to="/signup"
                className="rounded-lg border border-obsidian-700 px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-obsidian-850"
              >
                Sign up
              </Link>
            </div>
          </div>
        ) : existingForTarget ? (
          <div className="mt-4 rounded-lg border border-pitch-500/30 bg-pitch-500/10 p-3">
            <div className="flex items-center gap-2 text-xs font-semibold text-pitch-300">
              <CheckCircle2 className="h-4 w-4" />
              Prediction submitted for Over {existingForTarget.over}
            </div>
            <div className="mt-1 flex items-center justify-between text-xs text-slate-300 tabular-nums">
              <span>
                Your pick: <strong className="text-white">{existingForTarget.bucket} runs</strong>
              </span>
              <span className="rounded bg-obsidian-900/70 px-2 py-0.5 text-[10px] uppercase tracking-wider text-slate-400">
                Awaiting over end
              </span>
            </div>
          </div>
        ) : (
          <div className="mt-4">
            <div className="mb-2 flex items-center justify-between text-xs text-slate-400 tabular-nums">
              <span>
                Target: <strong className="text-white">Innings {target.innings}, Over {target.over}</strong>
              </span>
              <span className="text-[11px]">Over {scoreboard.current_over} is locked</span>
            </div>
            <div className="grid grid-cols-3 gap-2">
              {BUCKETS.map((b) => (
                <button
                  key={b.value}
                  disabled={submitting}
                  onClick={() => handleSubmit(b.value)}
                  className={`rounded-lg border px-2 py-2.5 text-center transition ${
                    selected === b.value && submitting
                      ? 'border-pitch-500 bg-pitch-500/20 text-white'
                      : 'border-obsidian-700 bg-obsidian-900 text-slate-200 hover:border-pitch-500/60 hover:bg-obsidian-850'
                  } disabled:opacity-50`}
                >
                  <div className="font-mono text-sm font-bold tabular-nums">{b.label}</div>
                  <div className="mt-0.5 text-[10px] text-slate-400">{b.hint}</div>
                </button>
              ))}
            </div>
          </div>
        )}

        {feedback && (
          <div
            className={`mt-3 rounded-lg px-3 py-2 text-xs ${
              feedback.type === 'ok'
                ? 'bg-pitch-500/10 text-pitch-300 border border-pitch-500/25'
                : 'bg-red-500/10 text-red-300 border border-red-500/25'
            }`}
          >
            {feedback.text}
          </div>
        )}
      </div>

      {!compact && (
        <div className="broadcast-card overflow-hidden">
          <div className="flex items-center justify-between border-b border-obsidian-700/70 px-4 py-3">
            <h3 className="text-sm font-semibold text-white">Your Prediction History</h3>
            <span className="text-xs text-slate-500 tabular-nums">{myPredictions.length} total</span>
          </div>
          {!user ? (
            <div className="p-6 text-center text-sm text-slate-400">
              Sign in to track your predictions and points.
            </div>
          ) : myPredictions.length === 0 ? (
            <div className="p-6 text-center text-sm text-slate-400">
              No predictions yet. Pick a bucket for the next over above.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-obsidian-700/60 bg-obsidian-900/60 text-[10px] uppercase tracking-wider text-slate-500">
                  <tr>
                    <th className="px-4 py-2.5">Over</th>
                    <th className="px-4 py-2.5">Pick</th>
                    <th className="px-4 py-2.5">Actual</th>
                    <th className="px-4 py-2.5">Result</th>
                    <th className="px-4 py-2.5 text-right">Points</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-obsidian-700/40 tabular-nums">
                  {myPredictions.map((p) => (
                    <tr key={p.id} className="hover:bg-obsidian-900/40">
                      <td className="px-4 py-2.5 font-mono text-slate-200">
                        I{p.innings} · Ov {p.over}
                      </td>
                      <td className="px-4 py-2.5 font-mono font-semibold text-white">{p.bucket}</td>
                      <td className="px-4 py-2.5 font-mono text-slate-300">
                        {p.status === 'scored' ? `${p.actual_runs} (${p.actual_bucket})` : '—'}
                      </td>
                      <td className="px-4 py-2.5">
                        {p.status === 'pending' ? (
                          <span className="rounded bg-obsidian-800 px-2 py-0.5 text-[10px] text-slate-400">
                            Pending
                          </span>
                        ) : p.outcome === 'exact' ? (
                          <span className="rounded bg-pitch-500/15 px-2 py-0.5 text-[10px] font-semibold text-pitch-400">
                            Exact
                          </span>
                        ) : p.outcome === 'adjacent' ? (
                          <span className="rounded bg-amber-500/15 px-2 py-0.5 text-[10px] font-semibold text-amber-300">
                            Adjacent
                          </span>
                        ) : (
                          <span className="rounded bg-red-500/10 px-2 py-0.5 text-[10px] text-red-300">
                            Miss
                          </span>
                        )}
                      </td>
                      <td className="px-4 py-2.5 text-right font-mono font-semibold text-white">
                        {p.status === 'scored' ? `+${p.points}` : '—'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
