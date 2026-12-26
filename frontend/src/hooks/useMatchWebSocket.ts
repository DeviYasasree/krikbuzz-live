import { useEffect, useRef, useState } from 'react';
import { buildWsUrl } from '../lib/api';

export type WsStatus = 'connecting' | 'connected' | 'replaying' | 'reconnecting' | 'disconnected';

interface UseMatchWebSocketOptions {
  matchId: string;
  initialSeq: number;
  enabled?: boolean;
  onEvent: (event: Record<string, unknown>) => void;
}

/**
 * Reliable WebSocket hook with automatic exponential-backoff reconnect and
 * exact `since={lastSeq}` replay so zero deliveries are missed.
 */
export function useMatchWebSocket({
  matchId,
  initialSeq,
  enabled = true,
  onEvent,
}: UseMatchWebSocketOptions) {
  const [status, setStatus] = useState<WsStatus>('connecting');
  const [replayedCount, setReplayedCount] = useState(0);
  const [lastSeq, setLastSeq] = useState(initialSeq);

  const lastSeqRef = useRef(initialSeq);
  const onEventRef = useRef(onEvent);
  const retryAttemptRef = useRef(0);

  onEventRef.current = onEvent;

  useEffect(() => {
    if (initialSeq > lastSeqRef.current) {
      lastSeqRef.current = initialSeq;
      setLastSeq(initialSeq);
    }
  }, [initialSeq]);

  useEffect(() => {
    if (!enabled) return;
    let disposed = false;
    let ws: WebSocket | null = null;
    let reconnectTimer: number | null = null;
    let pingTimer: number | null = null;

    const connect = () => {
      if (disposed) return;
      setStatus(retryAttemptRef.current > 0 ? 'reconnecting' : 'connecting');
      const url = buildWsUrl(matchId, lastSeqRef.current);
      ws = new WebSocket(url);

      ws.onopen = () => {
        if (disposed) return;
        retryAttemptRef.current = 0;
        setStatus('connected');
        pingTimer = window.setInterval(() => {
          if (ws && ws.readyState === WebSocket.OPEN) {
            ws.send('ping');
          }
        }, 25000);
      };

      ws.onmessage = (evt) => {
        if (disposed) return;
        try {
          const data = JSON.parse(evt.data) as Record<string, unknown>;
          const type = String(data.type || '');
          if (type === 'replay_start') {
            setStatus('replaying');
            setReplayedCount(Number(data.count || 0));
          } else if (type === 'replay_end') {
            setStatus('connected');
          } else if (type === 'ball') {
            const seq = Number(data.seq || 0);
            // Strictly ignore duplicate or out-of-order deliveries on client
            if (seq <= lastSeqRef.current) return;
            lastSeqRef.current = seq;
            setLastSeq(seq);
          }
          onEventRef.current(data);
        } catch {
          // Ignore malformed frames
        }
      };

      ws.onerror = () => {
        ws?.close();
      };

      ws.onclose = () => {
        if (pingTimer !== null) {
          window.clearInterval(pingTimer);
          pingTimer = null;
        }
        if (disposed) return;
        setStatus('reconnecting');
        const delay = Math.min(8000, 800 * Math.pow(1.6, retryAttemptRef.current));
        retryAttemptRef.current += 1;
        reconnectTimer = window.setTimeout(connect, delay);
      };
    };

    connect();

    return () => {
      disposed = true;
      if (reconnectTimer !== null) window.clearTimeout(reconnectTimer);
      if (pingTimer !== null) window.clearInterval(pingTimer);
      ws?.close();
      setStatus('disconnected');
    };
  }, [matchId, enabled]);

  return { status, replayedCount, lastSeq };
}
