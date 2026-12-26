import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { Brain, CheckCircle2, XCircle } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { apiRequest } from '../lib/api';
import type { IQQuestion } from '../types';

interface CricketIQCardProps {
  matchId: string;
  question: IQQuestion | null;
  onAnswered: () => void;
}

export const CricketIQCard: React.FC<CricketIQCardProps> = ({
  matchId,
  question,
  onAnswered,
}) => {
  const { user } = useAuth();
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!question) {
    return (
      <div className="broadcast-card p-4">
        <div className="flex items-center gap-2">
          <Brain className="h-4 w-4 text-pitch-400" />
          <h3 className="text-sm font-semibold text-white">Cricket IQ</h3>
          <span className="rounded bg-obsidian-800 px-1.5 py-0.5 text-[10px] font-medium uppercase text-slate-400">
            Bonus
          </span>
        </div>
        <p className="mt-2 text-xs text-slate-400">
          An event-based trivia question unlocks right after the current over completes (+5 IQ pts).
        </p>
      </div>
    );
  }

  const handleAnswer = async (idx: number) => {
    if (!user || submitting || question.answered) return;
    setSubmitting(true);
    setError(null);
    try {
      await apiRequest(
        `/api/matches/${matchId}/iq/${question.innings}/${question.over}/answer?cycle=${question.cycle}`,
        {
          method: 'POST',
          body: JSON.stringify({ option_index: idx }),
        }
      );
      onAnswered();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not submit answer.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="broadcast-card p-4">
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Brain className="h-4 w-4 text-pitch-400" />
          <h3 className="text-sm font-semibold text-white">Cricket IQ</h3>
        </div>
        <span className="rounded bg-obsidian-800 px-2 py-0.5 text-[10px] font-mono text-slate-300">
          Over {question.over} · +{question.points} IQ
        </span>
      </div>

      <p className="mt-2.5 text-xs font-medium leading-relaxed text-slate-200">
        {question.question}
      </p>

      <div className="mt-3 grid grid-cols-2 gap-2">
        {question.options.map((opt, idx) => {
          const ua = question.user_answer;
          let style =
            'border-obsidian-700 bg-obsidian-900 text-slate-200 hover:border-pitch-500/50 hover:bg-obsidian-850';
          if (ua) {
            if (idx === ua.correct_index) {
              style = 'border-pitch-500/60 bg-pitch-500/15 text-pitch-300 font-semibold';
            } else if (idx === ua.option_index && !ua.is_correct) {
              style = 'border-red-500/50 bg-red-500/15 text-red-300';
            } else {
              style = 'border-obsidian-700/60 bg-obsidian-900/50 text-slate-500';
            }
          }
          return (
            <button
              key={idx}
              disabled={!user || submitting || question.answered}
              onClick={() => handleAnswer(idx)}
              className={`rounded-lg border px-3 py-2 text-xs font-mono transition ${style} disabled:cursor-default`}
            >
              {opt}
            </button>
          );
        })}
      </div>

      {!user && (
        <div className="mt-2.5 text-[11px] text-slate-400">
          <Link to="/login" className="font-medium text-pitch-400 hover:underline">
            Log in
          </Link>{' '}
          to answer and earn Cricket IQ points (tracked separately from predictions).
        </div>
      )}

      {question.user_answer && (
        <div
          className={`mt-3 rounded-lg border px-3 py-2 text-xs ${
            question.user_answer.is_correct
              ? 'border-pitch-500/30 bg-pitch-500/10 text-pitch-300'
              : 'border-red-500/30 bg-red-500/10 text-red-300'
          }`}
        >
          <div className="flex items-center gap-1.5 font-semibold">
            {question.user_answer.is_correct ? (
              <>
                <CheckCircle2 className="h-3.5 w-3.5" />
                Correct! +{question.user_answer.points} IQ pts
              </>
            ) : (
              <>
                <XCircle className="h-3.5 w-3.5" />
                Not quite — check the verified recap below.
              </>
            )}
          </div>
          <p className="mt-1 text-[11px] text-slate-300">{question.user_answer.explanation}</p>
        </div>
      )}

      {error && <p className="mt-2 text-xs text-red-300">{error}</p>}
    </div>
  );
};
