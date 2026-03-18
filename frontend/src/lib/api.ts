import { AskMode, AskResponse, IngestResponse, IngestionLog, StatusResponse } from "@/lib/types";

export class ApiRequestError extends Error {
  logs: IngestionLog[];

  constructor(message: string, logs: IngestionLog[] = []) {
    super(message);
    this.name = "ApiRequestError";
    this.logs = logs;
  }
}

const DEFAULT_API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export function getApiBaseUrl(override?: string) {
  return override?.trim() || DEFAULT_API_BASE_URL;
}

async function request<T>(path: string, init?: RequestInit, baseUrl?: string): Promise<T> {
  const response = await fetch(`${getApiBaseUrl(baseUrl)}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    cache: "no-store",
  });

  if (!response.ok) {
    const body = await response.text();
    try {
      const parsed = JSON.parse(body) as { detail?: { message?: string; logs?: IngestionLog[] } };
      if (parsed.detail) {
        throw new ApiRequestError(
          parsed.detail.message || `Request failed with status ${response.status}`,
          parsed.detail.logs ?? [],
        );
      }
    } catch (error) {
      if (error instanceof ApiRequestError) {
        throw error;
      }
    }
    throw new ApiRequestError(body || `Request failed with status ${response.status}`);
  }

  return response.json() as Promise<T>;
}

export function fetchStatus(baseUrl?: string) {
  return request<StatusResponse>("/api/status", undefined, baseUrl);
}

export function ingestDocs(url: string, baseUrl?: string) {
  return request<IngestResponse>(
    "/api/ingest",
    {
      method: "POST",
      body: JSON.stringify({ url }),
    },
    baseUrl,
  );
}

export function askDocs(
  payload: {
    docset: string;
    question: string;
    mode: AskMode;
    language?: string;
    topK: number;
    strictMode?: boolean;
  },
  baseUrl?: string,
) {
  return request<AskResponse>(
    "/api/ask",
    {
      method: "POST",
      body: JSON.stringify({
        docset: payload.docset,
        question: payload.question,
        mode: payload.mode,
        language: payload.language || null,
        top_k: payload.topK,
        strict_mode: payload.strictMode ?? false,
      }),
    },
    baseUrl,
  );
}

export async function streamAskDocs(
  payload: {
    docset: string;
    question: string;
    mode: AskMode;
    language?: string;
    topK: number;
    strictMode?: boolean;
  },
  onEvent: (event: Record<string, unknown>) => void,
  baseUrl?: string,
) {
  const response = await fetch(`${getApiBaseUrl(baseUrl)}/api/ask/stream`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      docset: payload.docset,
      question: payload.question,
      mode: payload.mode,
      language: payload.language || null,
      top_k: payload.topK,
      strict_mode: payload.strictMode ?? false,
    }),
  });

  if (!response.ok || !response.body) {
    const body = await response.text();
    throw new ApiRequestError(body || `Request failed with status ${response.status}`);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) {
      break;
    }
    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split("\n");
    buffer = lines.pop() ?? "";

    for (const line of lines) {
      const trimmed = line.trim();
      if (!trimmed) {
        continue;
      }
      onEvent(JSON.parse(trimmed) as Record<string, unknown>);
    }
  }
}

export function resetIndex(baseUrl?: string) {
  return request<{ ok: boolean }>(
    "/api/reset",
    {
      method: "POST",
      body: JSON.stringify({}),
    },
    baseUrl,
  );
}
