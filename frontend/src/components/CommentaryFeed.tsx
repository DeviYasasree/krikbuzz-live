import React from 'react';
import { Sparkles } from 'lucide-react';
import type { CommentaryItem } from '../types';
import { BallChip } from './BallChip';

export const CommentaryFeed: React.FC<{ items: CommentaryItem[] }> = ({ items }) => {
  if (items.length === 0) {
    return (
      <div className="broadcast-card p-6 text-center text-sm text-slate-400">
        Waiting for live ball-by-ball commentary...
      </div>
    );
  }

  return (
    <div className="broadcast-card overflow-hidden">
      <div className="flex items-center justify-between border-b border-obsidian-700/70 px-4 py-3">
        <h3 className="text-sm font-semibold text-white">Ball-by-Ball Commentary</h3>
        <span className="text-[11px] text-slate-500">Latest {items.length} deliveries</span>
      </div>
      <div className="divide-y divide-obsidian-700/50 max-h-[540px] overflow-y-auto">
        {items.map((item) => (
          <div
            key={item.seq}
            className="ball-enter flex items-start gap-3.5 px-4 py-3.5 transition-colors hover:bg-obsidian-900/60"
          >
            <div className="flex w-12 shrink-0 flex-col items-center gap-1 pt-0.5">
              <span className="font-mono text-xs font-medium text-slate-400 tabular-nums">
                {item.display_over || `${item.over}.0`}
              </span>
              <BallChip
                label={item.label}
                isWicket={item.is_wicket}
                runsBat={item.runs_bat}
                size="sm"
              />
            </div>

            <div className="min-w-0 flex-1">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="text-xs font-medium text-slate-200">
                  <span className="text-slate-400">{item.bowler}</span>{' '}
                  <span className="text-slate-600">to</span>{' '}
                  <span className="text-white">{item.batter}</span>
                </div>
                <div className="flex items-center gap-2 text-[11px] text-slate-500 font-mono tabular-nums">
                  {item.score_after && <span>{item.score_after}</span>}
                  {item.commentary_source === 'gemini' && (
                    <span
                      className="inline-flex items-center gap-1 rounded bg-pitch-500/10 px-1.5 py-0.5 text-[10px] text-pitch-400"
                      title="AI commentary generated asynchronously"
                    >
                      <Sparkles className="h-2.5 w-2.5" />
                      AI
                    </span>
                  )}
                </div>
              </div>

              <p className="mt-1 text-sm leading-relaxed text-slate-300">
                {item.commentary ? (
                  item.commentary
                ) : (
                  <span className="italic text-slate-500">Generating commentary...</span>
                )}
              </p>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
