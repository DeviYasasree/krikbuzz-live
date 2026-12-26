import React, { useCallback, useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import {
  FileText,
  MessageSquare,
  Play,
  Radio,
  Shield,
  Sparkles,
  Target,
  Trophy,
} from 'lucide-react';
import { apiRequest } from '../lib/api';
import { useAuth } from '../context/AuthContext';
import { useMatchWebSocket } from '../hooks/useMatchWebSocket';
import { ScoreboardHeader } from '../components/ScoreboardHeader';
import { CommentaryFeed } from '../components/CommentaryFeed';
import { MatchPulsePanel } from '../components/MatchPulsePanel';
import { CricketIQCard } from '../components/CricketIQCard';
import { PredictionsPanel } from '../components/PredictionsPanel';
import { LeaderboardPanel } from '../components/LeaderboardPanel';
import { FanZoneChat } from '../components/FanZoneChat';
import { AskMatchPanel } from '../components/AskMatchPanel';
import { RecapPanel } from '../components/RecapPanel';
import type {
  ChatMessage,
  CommentaryItem,
  IQQuestion,
  LeaderboardRow,
  MatchPulse,
  MatchRecap,
  PredictionRecord,
  Scoreboard,
} from '../types';

type TabKey = 'live' | 'predictions' | 'leaderboard' | 'chat' | 'ask' | 'recap';

export const MatchCentrePage: React.FC = () => {
  const { matchId = 'demo' } = useParams<{ matchId: string }>();
  const { user } = useAuth();

  const [tab, setTab] = useState<TabKey>('live');
  const [scoreboard, setScoreboard] = useState<Scoreboard | null>(null);
  const [pulse, setPulse] = useState<MatchPulse | null>(null);
  const [recap, setRecap] = useState<MatchRecap | null>(null);
  const [commentary, setCommentary] = useState<CommentaryItem[]>([]);
  const [chatMessages, setChatMessages] = useState<ChatMessage[]>([]);
  const [leaderboard, setLeaderboard] = useState<LeaderboardRow[]>([]);
  const [myPredictions, setMyPredictions] = useState<PredictionRecord[]>([]);
  const [iqQuestions, setIqQuestions] = useState<IQQuestion[]>([]);
  const [viewers, setViewers] = useState(0);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [simulating, setSimulating] = useState(false);

  const loadLeaderboard = useCallback(() => {
    apiRequest<{ leaderboard: LeaderboardRow[] }>(`/api/matches/${matchId}/leaderboard`)
      .then((res) => setLeaderboard(res.leaderboard))
      .catch(() => {});
  }, [matchId]);

  const loadMyPredictions = useCallback(() => {
    if (!user) {
      setMyPredictions([]);
      return;
    }
    apiRequest<{ predictions: PredictionRecord[] }>(`/api/matches/${matchId}/predictions/me`)
      .then((res) => setMyPredictions(res.predictions))
      .catch(() => {});
  }, [matchId, user]);

  const loadIQ = useCallback(() => {
    apiRequest<{ questions: IQQuestion[] }>(`/api/matches/${matchId}/iq`)
      .then((res) => setIqQuestions(res.questions))
      .catch(() => {});
  }, [matchId]);

  const loadRecap = useCallback(() => {
    apiRequest<MatchRecap>(`/api/matches/${matchId}/recap`)
      .then((res) => setRecap(res))
      .catch(() => {});
  }, [matchId]);

  // Initial load of authoritative REST snapshot before WebSocket stream picks up
  useEffect(() => {
    setLoading(true);
    setLoadError(null);
    Promise.all([
      apiRequest<{
        scoreboard: Scoreboard;
        pulse: MatchPulse;
        recap: MatchRecap;
        recent_commentary: CommentaryItem[];
        viewers: number;
      }>(`/api/matches/${matchId}`),
      apiRequest<{ messages: ChatMessage[] }>(`/api/matches/${matchId}/chat`),
    ])
      .then(([detail, chat]) => {
        setScoreboard(detail.scoreboard);
        setPulse(detail.pulse);
        setRecap(detail.recap);
        setCommentary(detail.recent_commentary);
        setViewers(detail.viewers || 0);
        setChatMessages(chat.messages);
      })
      .catch((err) => {
        setLoadError(err instanceof Error ? err.message : 'Failed to load match.');
      })
      .finally(() => setLoading(false));

    loadLeaderboard();
    loadIQ();
  }, [matchId, loadLeaderboard, loadIQ]);

  useEffect(() => {
    loadMyPredictions();
    loadLeaderboard();
    loadIQ();
  }, [user, loadMyPredictions, loadLeaderboard, loadIQ]);

  const handleWsEvent = useCallback(
    (event: Record<string, unknown>) => {
      const type = String(event.type || '');
      if (type === 'ball') {
        const delivery = event.delivery as CommentaryItem | undefined;
        const sb = event.scoreboard as Scoreboard | undefined;
        const p = event.pulse as MatchPulse | undefined;
        if (sb) setScoreboard(sb);
        if (p) setPulse(p);
        if (delivery) {
          setCommentary((prev) => {
            if (prev.some((c) => c.seq === delivery.seq)) return prev;
            const entry: CommentaryItem = {
              seq: Number(event.seq ?? delivery.seq),
              innings: delivery.innings,
              over: delivery.over,
              display_over: delivery.display_over,
              label: delivery.label,
              batter: delivery.batter,
              bowler: delivery.bowler,
              runs_bat: delivery.runs_bat,
              total_runs: delivery.total_runs,
              is_wicket: delivery.is_wicket,
              is_legal: delivery.is_legal,
              score_after: delivery.score_after,
              commentary: (event.commentary as string | null) ?? delivery.commentary ?? null,
              commentary_source:
                (event.commentary_source as string | null) ?? delivery.commentary_source ?? null,
              timestamp: delivery.timestamp,
            };
            return [entry, ...prev].slice(0, 40);
          });
        }
      } else if (type === 'commentary') {
        const seq = Number(event.seq || 0);
        const text = String(event.commentary || '');
        const source = String(event.commentary_source || 'fallback');
        setCommentary((prev) =>
          prev.map((c) =>
            c.seq === seq ? { ...c, commentary: text, commentary_source: source } : c
          )
        );
      } else if (type === 'chat') {
        const msg = event.message as ChatMessage | undefined;
        if (msg) {
          setChatMessages((prev) => (prev.some((m) => m.id === msg.id) ? prev : [...prev, msg]));
        }
      } else if (type === 'viewers') {
        setViewers(Number(event.count || 0));
      } else if (type === 'prediction_scored') {
        loadLeaderboard();
        loadMyPredictions();
        loadRecap();
      } else if (type === 'iq') {
        loadIQ();
      } else if (type === 'recap') {
        loadRecap();
      }
    },
    [loadLeaderboard, loadMyPredictions, loadIQ, loadRecap]
  );

  const { status: wsStatus, replayedCount } = useMatchWebSocket({
    matchId,
    initialSeq: scoreboard?.seq ?? 0,
    enabled: Boolean(scoreboard),
    onEvent: handleWsEvent,
  });

  const handleSimulate = async (count: number) => {
    if (simulating) return;
    setSimulating(true);
    try {
      await apiRequest(`/api/matches/${matchId}/simulate`, {
        method: 'POST',
        body: JSON.stringify({ count }),
      });
    } catch {
      // handled silently / error state if needed
    } finally {
      setSimulating(false);
    }
  };

  if (loading) {
    return (
      <main className="mx-auto max-w-7xl px-4 py-12 sm:px-6">
        <div className="broadcast-card p-12 text-center text-sm text-slate-400">
          Loading live match centre...
        </div>
      </main>
    );
  }

  if (loadError || !scoreboard) {
    return (
      <main className="mx-auto max-w-7xl px-4 py-12 sm:px-6">
        <div className="broadcast-card border-red-500/30 p-8 text-center">
          <p className="text-sm font-medium text-red-300">{loadError || 'Match unavailable.'}</p>
        </div>
      </main>
    );
  }

  const tabs: { key: TabKey; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
    { key: 'live', label: 'Live', icon: Radio },
    { key: 'predictions', label: 'Predictions', icon: Target },
    { key: 'leaderboard', label: 'Leaderboard', icon: Trophy },
    { key: 'chat', label: 'Fan Zone', icon: MessageSquare },
    { key: 'ask', label: 'Ask Match', icon: Sparkles },
    { key: 'recap', label: 'Recap', icon: FileText },
  ];

  const activeInn = scoreboard.innings[scoreboard.innings.length - 1];

  return (
    <main className="mx-auto max-w-7xl space-y-5 px-4 py-5 sm:px-6 sm:py-6">
      {/* Live Scoreboard Header */}
      <ScoreboardHeader
        scoreboard={scoreboard}
        wsStatus={wsStatus}
        replayedCount={replayedCount}
        viewers={viewers}
      />

      {/* Admin Controls (ONLY visible to admin role) */}
      {user?.role === 'admin' && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-500/30 bg-amber-500/5 px-4 py-2.5">
          <div className="flex items-center gap-2 text-xs text-amber-200">
            <Shield className="h-4 w-4 text-amber-400" />
            <span className="font-semibold">Admin Simulation Controls</span>
            <span className="hidden text-amber-200/70 sm:inline">
              (Protected by admin role check)
            </span>
          </div>
          <div className="flex items-center gap-2">
            <button
              disabled={simulating}
              onClick={() => handleSimulate(1)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-amber-500/20 px-3 py-1.5 text-xs font-semibold text-amber-200 ring-1 ring-inset ring-amber-500/40 transition hover:bg-amber-500/30 disabled:opacity-50"
            >
              <Play className="h-3 w-3" />
              Next Ball
            </button>
            <button
              disabled={simulating}
              onClick={() => handleSimulate(6)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-amber-500/30 px-3 py-1.5 text-xs font-medium text-amber-200 transition hover:bg-amber-500/15 disabled:opacity-50"
            >
              +1 Over (6 balls)
            </button>
          </div>
        </div>
      )}

      {/* Navigation Tabs */}
      <div className="flex gap-1 overflow-x-auto rounded-xl border border-emerald-700/35 bg-[#050c09]/72 p-1 backdrop-blur-md">
        {tabs.map((t) => {
          const Icon = t.icon;
          const active = tab === t.key;
          return (
            <button
              key={t.key}
              onClick={() => {
                setTab(t.key);
                if (t.key === 'recap') loadRecap();
                if (t.key === 'leaderboard') loadLeaderboard();
              }}
              className={`inline-flex shrink-0 items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-semibold transition sm:text-sm ${
                active
                  ? 'bg-obsidian-800 text-white shadow-sm ring-1 ring-inset ring-obsidian-700'
                  : 'text-slate-400 hover:text-white hover:bg-obsidian-850'
              }`}
            >
              <Icon className={`h-3.5 w-3.5 ${active ? 'text-pitch-400' : ''}`} />
              {t.label}
            </button>
          );
        })}
      </div>

      {/* Main Content Grid */}
      {tab === 'live' && (
        <div className="grid gap-5 lg:grid-cols-[1.45fr_1fr]">
          <div className="space-y-5">
            <CommentaryFeed items={commentary} />

            {/* Compact Scorecard Tables */}
            {activeInn && (
              <div className="broadcast-card overflow-hidden">
                <div className="border-b border-obsidian-700/70 px-4 py-3 text-sm font-semibold text-white">
                  {activeInn.batting_team} Scorecard
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="border-b border-obsidian-700/60 bg-obsidian-900/60 text-[10px] uppercase tracking-wider text-slate-500">
                      <tr>
                        <th className="px-4 py-2">Batter</th>
                        <th className="px-3 py-2 text-right">R</th>
                        <th className="px-3 py-2 text-right">B</th>
                        <th className="px-3 py-2 text-right">4s</th>
                        <th className="px-3 py-2 text-right">6s</th>
                        <th className="px-4 py-2 text-right">SR</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-obsidian-700/40 tabular-nums">
                      {activeInn.batters.map((b) => (
                        <tr key={b.name} className="hover:bg-obsidian-900/40">
                          <td className="px-4 py-2">
                            <span className={b.out ? 'text-slate-400' : 'font-medium text-white'}>
                              {b.name}
                              {b.name === activeInn.striker && !b.out && (
                                <span className="ml-1 text-pitch-400">*</span>
                              )}
                            </span>
                            {b.out && (
                              <span className="ml-2 text-[10px] text-slate-500">{b.dismissal}</span>
                            )}
                          </td>
                          <td className="px-3 py-2 text-right font-mono font-semibold text-white">
                            {b.runs}
                          </td>
                          <td className="px-3 py-2 text-right font-mono text-slate-400">{b.balls}</td>
                          <td className="px-3 py-2 text-right font-mono text-slate-400">{b.fours}</td>
                          <td className="px-3 py-2 text-right font-mono text-slate-400">{b.sixes}</td>
                          <td className="px-4 py-2 text-right font-mono text-slate-300">
                            {b.strike_rate.toFixed(1)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </div>

          <div className="space-y-5">
            {pulse && <MatchPulsePanel pulse={pulse} />}
            <PredictionsPanel
              matchId={matchId}
              scoreboard={scoreboard}
              myPredictions={myPredictions}
              onSubmitted={() => {
                loadMyPredictions();
                loadLeaderboard();
              }}
              compact
            />
            <CricketIQCard
              matchId={matchId}
              question={iqQuestions[0] ?? null}
              onAnswered={() => {
                loadIQ();
                loadLeaderboard();
              }}
            />
          </div>
        </div>
      )}

      {tab === 'predictions' && (
        <div className="grid gap-5 lg:grid-cols-[1.3fr_0.9fr]">
          <PredictionsPanel
            matchId={matchId}
            scoreboard={scoreboard}
            myPredictions={myPredictions}
            onSubmitted={() => {
              loadMyPredictions();
              loadLeaderboard();
            }}
          />
          <div className="space-y-5">
            <LeaderboardPanel rows={leaderboard.slice(0, 10)} />
            <CricketIQCard
              matchId={matchId}
              question={iqQuestions[0] ?? null}
              onAnswered={() => {
                loadIQ();
                loadLeaderboard();
              }}
            />
          </div>
        </div>
      )}

      {tab === 'leaderboard' && <LeaderboardPanel rows={leaderboard} />}

      {tab === 'chat' && (
        <div className="grid gap-5 lg:grid-cols-[1.45fr_1fr]">
          <FanZoneChat matchId={matchId} messages={chatMessages} />
          <div className="space-y-5">
            {pulse && <MatchPulsePanel pulse={pulse} />}
          </div>
        </div>
      )}

      {tab === 'ask' && (
        <div className="grid gap-5 lg:grid-cols-[1.45fr_1fr]">
          <AskMatchPanel matchId={matchId} />
          <div className="space-y-5">
            {pulse && <MatchPulsePanel pulse={pulse} />}
          </div>
        </div>
      )}

      {tab === 'recap' && <RecapPanel recap={recap} />}
    </main>
  );
};
