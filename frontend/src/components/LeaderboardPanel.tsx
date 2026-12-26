import React from 'react';
import { Trophy } from 'lucide-react';
import type { LeaderboardRow } from '../types';

export const LeaderboardPanel: React.FC<{ rows: LeaderboardRow[] }> = ({ rows }) => {
  return (
    <div className="broadcast-card overflow-hidden">
      <div className="flex items-center justify-between border-b border-obsidian-700/70 px-4 py-3">
        <div className="flex items-center gap-2">
          <Trophy className="h-4 w-4 text-pitch-400" />
          <h3 className="text-sm font-semibold text-white">Prediction Leaderboard</h3>
        </div>
        <span className="text-[11px] text-slate-500">Cricket IQ points shown separately</span>
      </div>

      {rows.length === 0 ? (
        <div className="p-8 text-center text-sm text-slate-400">
          No predictions scored yet. Submit a prediction for the next over to appear on the board.
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-obsidian-700/60 bg-obsidian-900/60 text-[10px] uppercase tracking-wider text-slate-500">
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
            <tbody className="divide-y divide-obsidian-700/40 tabular-nums">
              {rows.map((r) => (
                <tr
                  key={r.user_id}
                  className={
                    r.is_current_user
                      ? 'bg-pitch-500/10 text-white'
                      : 'hover:bg-obsidian-900/40 text-slate-200'
                  }
                >
                  <td className="px-4 py-3 font-mono font-semibold">
                    {r.rank <= 3 ? (
                      <span
                        className={`inline-flex h-6 w-6 items-center justify-center rounded-full text-[11px] ${
                          r.rank === 1
                            ? 'bg-amber-500/20 text-amber-300 ring-1 ring-amber-500/40'
                            : r.rank === 2
                            ? 'bg-slate-400/20 text-slate-200 ring-1 ring-slate-400/40'
                            : 'bg-orange-500/20 text-orange-300 ring-1 ring-orange-500/40'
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
                      <span className="ml-2 rounded bg-pitch-500/20 px-1.5 py-0.5 text-[10px] font-semibold text-pitch-400">
                        You
                      </span>
                    )}
                  </td>
                  <td className="px-4 py-3 text-right font-mono text-sm font-bold text-pitch-400">
                    {r.total_points}
                  </td>
                  <td className="px-4 py-3 text-right font-mono">{r.correct_predictions}</td>
                  <td className="px-4 py-3 text-right font-mono text-slate-400">
                    {r.adjacent_predictions}
                  </td>
                  <td className="px-4 py-3 text-right font-mono">{r.accuracy.toFixed(1)}%</td>
                  <td className="px-4 py-3 text-right font-mono text-slate-400">{r.iq_points}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
