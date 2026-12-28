import type { ErrorEnvelope } from "./types";

export class ApiError extends Error {
  status: number;
  code: string;
  details: { field?: string; issue?: string }[];
  correlationId: string | null;

  constructor(
    status: number,
    code: string,
    message: string,
    details: { field?: string; issue?: string }[] = [],
    correlationId: string | null = null,
  ) {
    super(message);
    this.status = status;
    this.code = code;
    this.details = details;
    this.correlationId = correlationId;
  }
}

function readCookie(name: string): string | null {
  if (typeof document === "undefined") return null;
  const match = document.cookie
    .split("; ")
    .find((row) => row.startsWith(`${name}=`));
  return match ? decodeURIComponent(match.split("=")[1]) : null;
}

export type ApiFetchOptions = {
  method?: string;
  body?: unknown;
  headers?: Record<string, string>;
  formData?: FormData;
};

export async function apiFetch<T>(path: string, options: ApiFetchOptions = {}): Promise<T> {
  const method = options.method ?? (options.body || options.formData ? "POST" : "GET");
  const headers: Record<string, string> = { ...(options.headers ?? {}) };
  if (options.body !== undefined) headers["Content-Type"] = "application/json";
  if (method !== "GET" && method !== "HEAD") {
    const csrf = readCookie("kerjai_csrf");
    if (csrf) headers["X-CSRF-Token"] = csrf;
  }
  const response = await fetch(`/api/v1${path}`, {
    method,
    credentials: "include",
    headers,
    body: options.formData ?? (options.body !== undefined ? JSON.stringify(options.body) : undefined),
  });
  if (!response.ok) {
    let payload: ErrorEnvelope | null = null;
    try {
      payload = (await response.json()) as ErrorEnvelope;
    } catch {
      payload = null;
    }
    throw new ApiError(
      response.status,
      payload?.error.code ?? "REQUEST_FAILED",
      payload?.error.message ?? `Permintaan gagal (${response.status}).`,
      payload?.error.details ?? [],
      payload?.error.correlation_id ?? null,
    );
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}
