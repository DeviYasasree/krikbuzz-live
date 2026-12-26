import React from 'react';
import { Trophy } from 'lucide-react';
import type { LeaderboardRow } from '../types';

export const LeaderboardPanel: React.FC<{ rows: LeaderboardRow[] }> = ({ rows }) => {
  return (
    <div className="broadcast-card overflow-hidden">
      {/* Championship Trophy Header */}
      <div className="flex items-center justify-between gap-3 border-b border-amber-500/25 bg-gradient-to-r from-amber-500/10 via-[#0d1410] to-[#0a120f] px-4 py-3">
        <div className="flex items-center gap-3">
          <div className="h-11 w-11 shrink-0 overflow-hidden rounded-xl bg-white p-1 ring-1 ring-amber-400/50 shadow">
            <img
              src="/images/trophy.jpg"
              alt="Championship trophy"
              className="h-full w-full object-contain"
            />
          </div>
          <div>
            <div className="flex items-center gap-1.5">
              <Trophy className="h-3.5 w-3.5 text-amber-400" />
              <h3 className="text-sm font-bold text-white">Prediction Leaderboard</h3>
            </div>
            <p className="text-[11px] text-slate-400">
              Exact +10 · Adjacent +3 · Cricket IQ tracked separately
            </p>
          </div>
        </div>
      </div>

      {rows.length === 0 ? (
        <div className="p-8 text-center text-sm text-slate-400">
          No predictions scored yet. Predict the next over to claim the trophy spot!
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-emerald-900/50 bg-black/30 text-[10px] uppercase tracking-wider text-slate-400">
              <tr>
                <th className="px-4 py-2.5">Rank</th>
                <th className="px-4 py-2.5">Fan</th>
                <th className="px-4 py-2.5 text-right">Points</th>
                <th className="px-4 py-2.5 text-right">Exact</th>
                <th className="px-4 py-2.5 text-right">Adj</th>
                <th className="px-4 py-2.5 text-right">Accuracy</th>
                <th className="px-4 py-2.5 text-right">IQ Pts</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-emerald-900/40 tabular-nums">
              {rows.map((r) => (
                <tr
                  key={r.user_id}
                  className={
                    r.is_current_user
                      ? 'bg-emerald-500/12 text-white'
                      : 'hover:bg-emerald-950/35 text-slate-200'
                  }
                >
                  <td className="px-4 py-3 font-mono font-semibold">
                    {r.rank <= 3 ? (
                      <span
                        className={`inline-flex h-6 w-6 items-center justify-center rounded-full text-[11px] font-bold ${
                          r.rank === 1
                            ? 'bg-amber-500/25 text-amber-300 ring-1 ring-amber-400/60'
                            : r.rank === 2
                            ? 'bg-slate-300/20 text-slate-100 ring-1 ring-slate-300/40'
                            : 'bg-orange-500/20 text-orange-300 ring-1 ring-orange-400/40'
                        }`}
                      >
                        {r.rank}
                      </span>
                    ) : (
                      <span className="pl-2 text-slate-400">#{r.rank}</span>
                    )}
                  </td>
                  <td className="px-4 py-3 font-medium">
                    {r.username}
                    {r.is_current_user && (
                      <span className="ml-2 rounded bg-emerald-500/20 px-1.5 py-0.5 text-[10px] font-semibold text-emerald-300">
                        You
                      </span>
                    )}
                  </td>
                  <td className="px-4 py-3 text-right font-mono text-sm font-bold text-amber-300">
                    {r.total_points}
                  </td>
                  <td className="px-4 py-3 text-right font-mono">{r.correct_predictions}</td>
                  <td className="px-4 py-3 text-right font-mono text-slate-400">
                    {r.adjacent_predictions}
                  </td>
                  <td className="px-4 py-3 text-right font-mono">{r.accuracy.toFixed(1)}%</td>
                  <td className="px-4 py-3 text-right font-mono text-emerald-300/80">
                    {r.iq_points}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
