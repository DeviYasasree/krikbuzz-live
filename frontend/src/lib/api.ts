const API_BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, '') || '';
const WS_BASE = (import.meta.env.VITE_WS_BASE_URL as string | undefined)?.replace(/\/$/, '') || '';

export function buildWsUrl(matchId: string, sinceSeq: number): string {
  if (WS_BASE) {
    return `${WS_BASE}/ws?matchId=${encodeURIComponent(matchId)}&since=${sinceSeq}`;
  }
  const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  return `${proto}//${window.location.host}/ws?matchId=${encodeURIComponent(matchId)}&since=${sinceSeq}`;
}

export class ApiError extends Error {
  status: number;
  detail: unknown;

  constructor(status: number, message: string, detail?: unknown) {
    super(message);
    this.status = status;
    this.detail = detail;
  }
}

export function getStoredToken(): string | null {
  try {
    return localStorage.getItem('krikbuzz_token');
  } catch {
    return null;
  }
}

export function setStoredToken(token: string | null): void {
  try {
    if (token) localStorage.setItem('krikbuzz_token', token);
    else localStorage.removeItem('krikbuzz_token');
  } catch {
    // ignore storage errors
  }
}

export async function apiRequest<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...((options.headers as Record<string, string>) || {}),
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  const data = await res.json().catch(() => null);
  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    if (data?.detail) {
      if (typeof data.detail === 'string') msg = data.detail;
      else if (typeof data.detail === 'object' && data.detail.message) msg = data.detail.message;
      else if (Array.isArray(data.detail) && data.detail[0]?.msg) msg = data.detail[0].msg;
    }
    throw new ApiError(res.status, msg, data?.detail);
  }
  return data as T;
}
