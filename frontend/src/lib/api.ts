import { TokenResponse } from "./types";

export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://localhost:8000/api/v1";

const ACCESS_TOKEN_KEY = "omega_access_token";
const REFRESH_TOKEN_KEY = "omega_refresh_token";
const CSRF_TOKEN_KEY = "omega_csrf_token";

export class ApiError extends Error {
  status: number;
  code: string;
  requestId?: string;

  constructor(message: string, status: number, code = "api_error", requestId?: string) {
    super(message);
    this.status = status;
    this.code = code;
    this.requestId = requestId;
  }
}

export function getStoredTokens(): {
  accessToken: string | null;
  refreshToken: string | null;
  csrfToken: string | null;
} {
  if (typeof window === "undefined") {
    return { accessToken: null, refreshToken: null, csrfToken: null };
  }
  return {
    accessToken: window.localStorage.getItem(ACCESS_TOKEN_KEY),
    refreshToken: window.localStorage.getItem(REFRESH_TOKEN_KEY),
    csrfToken: window.localStorage.getItem(CSRF_TOKEN_KEY),
  };
}

export function saveTokens(tokens: TokenResponse): void {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(ACCESS_TOKEN_KEY, tokens.access_token);
  window.localStorage.setItem(REFRESH_TOKEN_KEY, tokens.refresh_token);
  window.localStorage.setItem(CSRF_TOKEN_KEY, tokens.csrf_token);
}

export function clearTokens(): void {
  if (typeof window === "undefined") return;
  window.localStorage.removeItem(ACCESS_TOKEN_KEY);
  window.localStorage.removeItem(REFRESH_TOKEN_KEY);
  window.localStorage.removeItem(CSRF_TOKEN_KEY);
}

async function tryRefreshToken(): Promise<boolean> {
  const { refreshToken } = getStoredTokens();
  if (!refreshToken) return false;
  try {
    const res = await fetch(`${API_BASE}/auth/refresh`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ refresh_token: refreshToken }),
    });
    if (!res.ok) {
      clearTokens();
      return false;
    }
    const data = (await res.json()) as TokenResponse;
    saveTokens(data);
    return true;
  } catch {
    return false;
  }
}

interface RequestOptions extends Omit<RequestInit, "body"> {
  body?: unknown;
  isFormData?: boolean;
  skipAuth?: boolean;
  _retried?: boolean;
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { accessToken, csrfToken } = getStoredTokens();
  const headers = new Headers(options.headers);

  if (!options.skipAuth && accessToken) {
    headers.set("Authorization", `Bearer ${accessToken}`);
  }
  if (csrfToken && options.method && !["GET", "HEAD", "OPTIONS"].includes(options.method)) {
    headers.set("X-CSRF-Token", csrfToken);
  }

  let body: BodyInit | undefined;
  if (options.isFormData && options.body instanceof FormData) {
    body = options.body;
  } else if (options.body !== undefined) {
    headers.set("Content-Type", "application/json");
    body = JSON.stringify(options.body);
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
    body,
    credentials: "include",
  });

  if (res.status === 401 && !options.skipAuth && !options._retried) {
    const refreshed = await tryRefreshToken();
    if (refreshed) {
      return apiRequest<T>(path, { ...options, _retried: true });
    }
  }

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    let code = `http_${res.status}`;
    let requestId: string | undefined;
    try {
      const errJson = (await res.json()) as {
        error?: { message?: string; code?: string; request_id?: string };
      };
      if (errJson?.error?.message) message = errJson.error.message;
      if (errJson?.error?.code) code = errJson.error.code;
      if (errJson?.error?.request_id) requestId = errJson.error.request_id;
    } catch {
      // Keep safe fallback message
    }
    throw new ApiError(message, res.status, code, requestId);
  }

  if (res.status === 204) {
    return undefined as T;
  }
  return (await res.json()) as T;
}
