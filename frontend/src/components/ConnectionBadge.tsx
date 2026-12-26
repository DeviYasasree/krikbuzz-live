import React from 'react';
import { Radio, RefreshCw, WifiOff } from 'lucide-react';
import type { WsStatus } from '../hooks/useMatchWebSocket';

export const ConnectionBadge: React.FC<{ status: WsStatus; replayedCount?: number }> = ({
  status,
  replayedCount = 0,
}) => {
  if (status === 'connected') {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full bg-pitch-500/10 px-2.5 py-1 text-xs font-medium text-pitch-400 ring-1 ring-inset ring-pitch-500/25">
        <span className="h-1.5 w-1.5 rounded-full bg-pitch-400 live-dot" />
        Live Sync
      </span>
    );
  }
  if (status === 'replaying') {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-500/10 px-2.5 py-1 text-xs font-medium text-amber-300 ring-1 ring-inset ring-amber-500/25">
        <RefreshCw className="h-3 w-3 animate-spin" />
        Replaying {replayedCount > 0 ? `${replayedCount}` : ''}
      </span>
    );
  }
  if (status === 'reconnecting' || status === 'connecting') {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-500/10 px-2.5 py-1 text-xs font-medium text-amber-300 ring-1 ring-inset ring-amber-500/25">
        <Radio className="h-3 w-3 animate-pulse" />
        {status === 'reconnecting' ? 'Reconnecting' : 'Connecting'}
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1.5 rounded-full bg-slate-800 px-2.5 py-1 text-xs font-medium text-slate-400 ring-1 ring-inset ring-slate-700">
      <WifiOff className="h-3 w-3" />
      Offline
    </span>
  );
};
