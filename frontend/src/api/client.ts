import type { Session } from './types';

const BASE = import.meta.env.VITE_API_URL ?? '/api/v1';

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
    readonly details: Record<string, string> = {},
  ) {
    super(message);
  }
}

// The access token lives only in memory, so scripts cannot read it from storage.
let accessToken: string | null = null;
let onSignedOut: () => void = () => {};
let refreshing: Promise<Session | null> | null = null;

export const setAccessToken = (token: string | null) => {
  accessToken = token;
};
export const setSignedOutHandler = (handler: () => void) => {
  onSignedOut = handler;
};

export function csrfToken(): string | null {
  const match = document.cookie.match(/(?:^|; )csrf_refresh_token=([^;]+)/);
  return match?.[1] ? decodeURIComponent(match[1]) : null;
}

async function send(path: string, method: string, body?: unknown): Promise<Response> {
  const headers: Record<string, string> = {};
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  if (accessToken) headers.Authorization = `Bearer ${accessToken}`;
  const csrf = csrfToken();
  if (csrf && path.startsWith('/auth/')) headers['X-CSRF-TOKEN'] = csrf;
  try {
    return await fetch(`${BASE}${path}`, {
      method,
      headers,
      credentials: 'include',
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, 'NETWORK', 'Cannot reach the server. Check your connection.');
  }
}

async function toError(response: Response): Promise<ApiError> {
  const data = await response.json().catch(() => null);
  const error = data?.error;
  return new ApiError(
    response.status,
    error?.code ?? 'UNKNOWN',
    error?.message ?? 'Something went wrong.',
    error?.details,
  );
}

/** Exchange the refresh cookie for a new access token. Concurrent callers share one request. */
export function refreshSession(): Promise<Session | null> {
  if (!csrfToken()) return Promise.resolve(null);
  refreshing ??= send('/auth/refresh', 'POST')
    .then(async (response) => {
      if (!response.ok) return null;
      const session = (await response.json()) as Session;
      accessToken = session.access_token;
      return session;
    })
    .catch(() => null)
    .finally(() => {
      refreshing = null;
    });
  return refreshing;
}

const SESSION_ERRORS = ['TOKEN_EXPIRED', 'TOKEN_REVOKED', 'INVALID_TOKEN'];

async function authorised(path: string, method: string, body?: unknown): Promise<Response> {
  let response = await send(path, method, body);
  if (response.status === 401 && accessToken) {
    const { code } = await toError(response.clone());
    if (SESSION_ERRORS.includes(code)) {
      if (!(await refreshSession())) {
        accessToken = null;
        onSignedOut();
      }
      response = await send(path, method, body);
    }
  }
  if (!response.ok) throw await toError(response);
  return response;
}

export async function request<T>(path: string, method = 'GET', body?: unknown): Promise<T> {
  const response = await authorised(path, method, body);
  return (response.status === 204 ? undefined : await response.json()) as T;
}

export async function download(path: string): Promise<Blob> {
  return (await authorised(path, 'GET')).blob();
}
