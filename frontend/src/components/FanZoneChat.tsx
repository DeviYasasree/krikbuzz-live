import React, { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { AlertTriangle, MessageSquare, Send, ShieldCheck } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { apiRequest } from '../lib/api';
import type { ChatMessage } from '../types';

interface FanZoneChatProps {
  matchId: string;
  messages: ChatMessage[];
}

export const FanZoneChat: React.FC<FanZoneChatProps> = ({ matchId, messages }) => {
  const { user } = useAuth();
  const [text, setText] = useState('');
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const listEndRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    listEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages.length]);

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!text.trim() || sending || !user) return;
    setSending(true);
    setError(null);
    try {
      await apiRequest(`/api/matches/${matchId}/chat`, {
        method: 'POST',
        body: JSON.stringify({ text: text.trim() }),
      });
      setText('');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Message could not be sent.');
    } finally {
      setSending(false);
    }
  };

  const formatTime = (iso: string) => {
    try {
      return new Date(iso).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    } catch {
      return '';
    }
  };

  return (
    <div className="broadcast-card flex h-[540px] flex-col overflow-hidden">
      <div className="flex items-center justify-between border-b border-obsidian-700/70 px-4 py-3">
        <div className="flex items-center gap-2">
          <MessageSquare className="h-4 w-4 text-pitch-400" />
          <h3 className="text-sm font-semibold text-white">Fan Zone Chat</h3>
        </div>
        <span className="inline-flex items-center gap-1 text-[11px] text-slate-400">
          <ShieldCheck className="h-3.5 w-3.5 text-pitch-400" />
          Moderated · 5 msgs / 10s
        </span>
      </div>

      <div className="flex-1 space-y-3 overflow-y-auto p-4">
        {messages.length === 0 ? (
          <div className="flex h-full items-center justify-center text-center text-sm text-slate-500">
            No messages yet. Start the match conversation!
          </div>
        ) : (
          messages.map((m) => {
            const isMine = user?.id === m.user_id;
            return (
              <div key={m.id} className={`flex flex-col ${isMine ? 'items-end' : 'items-start'}`}>
                <div className="mb-1 flex items-center gap-2 text-[11px]">
                  <span className={`font-semibold ${isMine ? 'text-pitch-400' : 'text-slate-300'}`}>
                    {m.username}
                  </span>
                  {m.role === 'admin' && (
                    <span className="rounded bg-amber-500/15 px-1 py-0.5 text-[9px] font-semibold uppercase text-amber-300">
                      Admin
                    </span>
                  )}
                  <span className="text-slate-500 tabular-nums">{formatTime(m.created_at)}</span>
                </div>
                <div
                  className={`max-w-[82%] rounded-xl px-3 py-2 text-sm leading-relaxed ${
                    isMine
                      ? 'bg-pitch-600/20 text-slate-100 ring-1 ring-inset ring-pitch-500/30'
                      : 'bg-obsidian-850 text-slate-200 ring-1 ring-inset ring-obsidian-700/70'
                  }`}
                >
                  {m.text}
                </div>
              </div>
            );
          })
        )}
        <div ref={listEndRef} />
      </div>

      <div className="border-t border-obsidian-700/70 bg-obsidian-900/60 p-3">
        {error && (
          <div className="mb-2 flex items-start gap-2 rounded-lg border border-red-500/30 bg-red-500/10 px-3 py-2 text-xs text-red-300">
            <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
            <span>{error}</span>
          </div>
        )}
        {user ? (
          <form onSubmit={handleSend} className="flex items-center gap-2">
            <input
              type="text"
              value={text}
              onChange={(e) => setText(e.target.value)}
              maxLength={400}
              placeholder="React to the match..."
              className="flex-1 rounded-lg border border-obsidian-700 bg-obsidian-950 px-3 py-2 text-sm text-white placeholder-slate-500 outline-none focus:border-pitch-500"
            />
            <button
              type="submit"
              disabled={!text.trim() || sending}
              className="inline-flex items-center gap-1.5 rounded-lg bg-pitch-600 px-3.5 py-2 text-sm font-semibold text-white transition hover:bg-pitch-500 disabled:opacity-40"
            >
              <Send className="h-3.5 w-3.5" />
              Send
            </button>
          </form>
        ) : (
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Log in to join the live match conversation.</span>
            <Link
              to="/login"
              className="rounded-lg bg-pitch-600 px-3 py-1.5 font-semibold text-white hover:bg-pitch-500"
            >
              Log in
            </Link>
          </div>
        )}
      </div>
    </div>
  );
};
