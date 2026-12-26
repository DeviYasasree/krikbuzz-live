import React, { useState } from 'react';
import { Bot, CheckCircle2, HelpCircle, Send, Sparkles } from 'lucide-react';
import { apiRequest } from '../lib/api';

const SUGGESTIONS = [
  'Who is the top scorer?',
  'What is the current run rate?',
  'How many wickets have fallen?',
  'Which bowler has taken the most wickets?',
  'How many boundaries have been hit?',
  'What happened in the last over?',
];

interface QAEntry {
  id: string;
  question: string;
  answer: string;
  grounded: boolean;
  mode: 'ai' | 'fallback' | 'refusal';
  facts: string[];
}

export const AskMatchPanel: React.FC<{ matchId: string }> = ({ matchId }) => {
  const [question, setQuestion] = useState('');
  const [loading, setLoading] = useState(false);
  const [entries, setEntries] = useState<QAEntry[]>([]);

  const submitQuestion = async (q: string) => {
    const trimmed = q.trim();
    if (!trimmed || loading) return;
    setLoading(true);
    setQuestion('');
    try {
      const res = await apiRequest<{
        answer: string;
        grounded: boolean;
        mode: 'ai' | 'fallback' | 'refusal';
        facts: string[];
      }>(`/api/matches/${matchId}/ask`, {
        method: 'POST',
        body: JSON.stringify({ question: trimmed }),
      });
      setEntries((prev) => [
        ...prev,
        {
          id: `${Date.now()}-${Math.random()}`,
          question: trimmed,
          answer: res.answer,
          grounded: res.grounded,
          mode: res.mode,
          facts: res.facts || [],
        },
      ]);
    } catch (err) {
      setEntries((prev) => [
        ...prev,
        {
          id: `${Date.now()}-err`,
          question: trimmed,
          answer: err instanceof Error ? err.message : 'Unable to answer right now.',
          grounded: false,
          mode: 'refusal',
          facts: [],
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="broadcast-card flex h-[540px] flex-col overflow-hidden">
      <div className="flex items-center justify-between border-b border-obsidian-700/70 px-4 py-3">
        <div className="flex items-center gap-2">
          <Sparkles className="h-4 w-4 text-pitch-400" />
          <h3 className="text-sm font-semibold text-white">Ask the Match</h3>
        </div>
        <span className="text-[11px] text-slate-400">Grounded in stored deliveries</span>
      </div>

      <div className="flex-1 space-y-4 overflow-y-auto p-4">
        {entries.length === 0 ? (
          <div className="space-y-4">
            <div className="rounded-lg border border-obsidian-700/70 bg-obsidian-900/60 p-4">
              <div className="flex items-center gap-2 text-sm font-medium text-white">
                <Bot className="h-4 w-4 text-pitch-400" />
                Verified Match Intelligence
              </div>
              <p className="mt-1.5 text-xs leading-relaxed text-slate-400">
                Every answer is retrieved from actual persisted ball-by-ball records before phrasing.
                If data isn&apos;t available in this match, I will tell you honestly rather than guess.
              </p>
            </div>
            <div>
              <div className="mb-2 text-[10px] font-semibold uppercase tracking-wider text-slate-500">
                Suggested Questions
              </div>
              <div className="grid gap-2 sm:grid-cols-2">
                {SUGGESTIONS.map((s) => (
                  <button
                    key={s}
                    onClick={() => submitQuestion(s)}
                    className="rounded-lg border border-obsidian-700 bg-obsidian-900 px-3 py-2 text-left text-xs text-slate-200 transition hover:border-pitch-500/50 hover:bg-obsidian-850"
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>
          </div>
        ) : (
          entries.map((item) => (
            <div key={item.id} className="space-y-2">
              <div className="flex justify-end">
                <div className="max-w-[85%] rounded-xl bg-pitch-600/20 px-3.5 py-2 text-sm text-white ring-1 ring-inset ring-pitch-500/30">
                  {item.question}
                </div>
              </div>
              <div className="max-w-[92%] rounded-xl border border-obsidian-700/80 bg-obsidian-900/80 p-3.5">
                <div className="mb-1.5 flex items-center gap-2 text-[10px] font-semibold uppercase tracking-wider">
                  {item.grounded ? (
                    <span className="inline-flex items-center gap-1 text-pitch-400">
                      <CheckCircle2 className="h-3 w-3" />
                      Verified Data ({item.mode === 'ai' ? 'AI phrased' : 'Deterministic'})
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 text-amber-300">
                      <HelpCircle className="h-3 w-3" />
                      Not enough verified data
                    </span>
                  )}
                </div>
                <p className="text-sm leading-relaxed text-slate-200">{item.answer}</p>
                {item.facts.length > 0 && (
                  <div className="mt-2.5 space-y-1 border-t border-obsidian-700/60 pt-2">
                    <div className="text-[10px] uppercase tracking-wider text-slate-500">
                      Retrieved Facts
                    </div>
                    {item.facts.map((f, i) => (
                      <div key={i} className="font-mono text-[11px] text-slate-400">
                        • {f}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          ))
        )}
        {loading && (
          <div className="text-xs italic text-slate-500">Checking verified match records...</div>
        )}
      </div>

      <div className="border-t border-obsidian-700/70 bg-obsidian-900/60 p-3">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            submitQuestion(question);
          }}
          className="flex items-center gap-2"
        >
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Ask about batters, bowlers, overs, boundaries, run rate..."
            className="flex-1 rounded-lg border border-obsidian-700 bg-obsidian-950 px-3 py-2 text-sm text-white placeholder-slate-500 outline-none focus:border-pitch-500"
          />
          <button
            type="submit"
            disabled={!question.trim() || loading}
            className="inline-flex items-center gap-1.5 rounded-lg bg-pitch-600 px-3.5 py-2 text-sm font-semibold text-white transition hover:bg-pitch-500 disabled:opacity-40"
          >
            <Send className="h-3.5 w-3.5" />
            Ask
          </button>
        </form>
      </div>
    </div>
  );
};
