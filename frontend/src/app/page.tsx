"use client";

import { useCallback, useEffect, useState, useTransition } from "react";
import { Database, MessageSquareText, RotateCcw, Upload } from "lucide-react";

import { ActivityPanel } from "@/components/ActivityPanel";
import { AnswerPanel } from "@/components/AnswerPanel";
import { ChatBox } from "@/components/ChatBox";
import { CitationsPanel } from "@/components/CitationsPanel";
import { IngestForm } from "@/components/IngestForm";
import { IngestionLogPanel } from "@/components/IngestionLogPanel";
import { SettingsPanel } from "@/components/SettingsPanel";
import { SourcesPanel } from "@/components/SourcesPanel";
import { StatusBadge } from "@/components/StatusBadge";
import { Button } from "@/components/ui/button";
import { useToast } from "@/components/ui/toast";
import {
  ApiRequestError,
  fetchStatus,
  getApiBaseUrl,
  ingestDocs,
  resetIndex,
  streamAskDocs,
} from "@/lib/api";
import { AskResponse, IngestionLog, StatusResponse } from "@/lib/types";

const DEFAULT_TOP_K = 5;

export default function HomePage() {
  const { pushToast } = useToast();
  const [activeTab, setActiveTab] = useState<"chat" | "ingest">("chat");
  const [apiBaseUrl, setApiBaseUrl] = useState(getApiBaseUrl());
  const [topK, setTopK] = useState(DEFAULT_TOP_K);
  const [strictMode, setStrictMode] = useState(false);
  const [status, setStatus] = useState<StatusResponse | null>(null);
  const [selectedDocset, setSelectedDocset] = useState<string | null>(null);
  const [response, setResponse] = useState<AskResponse | null>(null);
  const [ingestionLogs, setIngestionLogs] = useState<IngestionLog[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [askLoading, setAskLoading] = useState(false);
  const [askStatusMessage, setAskStatusMessage] = useState<string | null>(null);
  const [askActivityLog, setAskActivityLog] = useState<string[]>([]);
  const [askRequest, setAskRequest] = useState<{
    question: string;
    mode: "explain" | "implementation";
    language?: string;
    docset: string;
  } | null>(null);
  const [statusPending, startStatusTransition] = useTransition();

  const loadStatus = useCallback(
    async (baseUrl = apiBaseUrl) => {
      startStatusTransition(() => {
        void (async () => {
          try {
            const nextStatus = await fetchStatus(baseUrl);
            setStatus(nextStatus);
            setSelectedDocset((current) => current ?? nextStatus.latest_sources[0] ?? null);
          } catch {
            setStatus(null);
            setSelectedDocset(null);
          }
        })();
      });
    },
    [apiBaseUrl, startStatusTransition],
  );

  useEffect(() => {
    void loadStatus(apiBaseUrl);
  }, [apiBaseUrl, loadStatus]);

  async function handleIngest(url: string) {
    setError(null);
    try {
      const result = await ingestDocs(url, apiBaseUrl);
      setIngestionLogs(result.logs);
      for (const log of result.logs) {
        pushToast({
          title: log.level === "error" ? "Ingest error" : "Ingest log",
          message: log.message,
          level: log.level,
        });
      }
      await loadStatus(apiBaseUrl);
    } catch (err) {
      if (err instanceof ApiRequestError) {
        setIngestionLogs(err.logs);
        for (const log of err.logs) {
          pushToast({
            title: log.level === "error" ? "Ingest error" : "Ingest log",
            message: log.message,
            level: log.level,
          });
        }
      }
      throw err;
    }
  }

  async function handleAsk(payload: { question: string; mode: "explain" | "implementation"; language?: string }) {
    setError(null);
    if (!selectedDocset) {
      setError("Select or ingest a docset before asking a question.");
      return;
    }

    setAskLoading(true);
    setAskStatusMessage("Searching indexed docs…");
    setAskActivityLog(["Searching indexed docs…"]);
    setAskRequest({
      question: payload.question,
      mode: payload.mode,
      language: payload.language,
      docset: selectedDocset,
    });
    setResponse({
      answer: "",
      implementation_steps: [],
      code_examples: [],
      citations: [],
      retrieved_chunks: [],
      confidence: 0,
    });

    try {
      await streamAskDocs(
        {
          docset: selectedDocset,
          question: payload.question,
          mode: payload.mode,
          language: payload.language,
          topK,
          strictMode,
        },
        (event) => {
          if (event.type === "status" && typeof event.message === "string") {
            setAskStatusMessage(event.message);
            setAskActivityLog((current) =>
              current[current.length - 1] === event.message ? current : [...current, event.message],
            );
            return;
          }
          if (event.type === "answer_delta" && typeof event.delta === "string") {
            setResponse((current) =>
              current
                ? {
                    ...current,
                    answer: `${current.answer}${event.delta}`,
                  }
                : current,
            );
            return;
          }
          if (event.type === "result" && event.data) {
            setResponse(event.data as AskResponse);
            setAskStatusMessage(null);
          }
        },
        apiBaseUrl,
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to answer question.");
    } finally {
      setAskLoading(false);
    }
  }

  async function handleReset() {
    setError(null);
    await resetIndex(apiBaseUrl);
    setResponse(null);
    setIngestionLogs([]);
    await loadStatus(apiBaseUrl);
  }

  return (
    <main className="min-h-screen px-4 py-8 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-7xl">
        <div className="mb-8 flex flex-col gap-6 rounded-[2rem] border border-white/70 bg-white/75 p-6 shadow-panel backdrop-blur sm:p-8">
          <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
            <div className="max-w-2xl">
              <p className="text-sm font-semibold uppercase tracking-[0.3em] text-slate-500">docsrag</p>
              <h1 className="mt-3 text-4xl font-semibold tracking-tight text-slate-950 sm:text-5xl">
                Grounded answers over public technical documentation.
              </h1>
              <p className="mt-4 max-w-xl text-base leading-7 text-slate-600">
                Crawl a docs site, index it locally with Chroma, and ask citation-backed questions through a
                backend-first RAG stack.
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-3">
              <StatusBadge status={status} />
              <SettingsPanel
                apiBaseUrl={apiBaseUrl}
                topK={topK}
                strictMode={strictMode}
                onApiBaseUrlChange={setApiBaseUrl}
                onTopKChange={setTopK}
                onStrictModeChange={setStrictMode}
              />
              <Button variant="outline" size="sm" onClick={() => void handleReset()}>
                <RotateCcw className="mr-2 h-4 w-4" />
                Reset index
              </Button>
            </div>
          </div>
          <div className="grid gap-4 sm:grid-cols-3">
            <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4">
              <p className="text-sm text-slate-500">Indexed documents</p>
              <p className="mt-2 text-2xl font-semibold text-slate-950">{status?.indexed_documents ?? 0}</p>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4">
              <p className="text-sm text-slate-500">Indexed chunks</p>
              <p className="mt-2 text-2xl font-semibold text-slate-950">{status?.indexed_chunks ?? 0}</p>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4">
              <p className="text-sm text-slate-500">Models</p>
              <p className="mt-2 flex items-center gap-2 text-sm font-medium text-slate-900">
                <Database className="h-4 w-4" />
                {status ? `${status.embedding_model} / ${status.llm_model}` : "Unavailable"}
              </p>
            </div>
          </div>
        </div>

        <div className="mb-6 flex gap-3">
          <Button variant={activeTab === "chat" ? "default" : "outline"} onClick={() => setActiveTab("chat")}>
            <MessageSquareText className="mr-2 h-4 w-4" />
            Ask & Answer
          </Button>
          <Button variant={activeTab === "ingest" ? "default" : "outline"} onClick={() => setActiveTab("ingest")}>
            <Upload className="mr-2 h-4 w-4" />
            Ingest
          </Button>
        </div>

        {activeTab === "chat" ? (
          <div className="grid gap-6 xl:grid-cols-[0.95fr_1.2fr_0.95fr]">
            <div className="space-y-6">
              <ChatBox
                docset={selectedDocset}
                availableDocsets={status?.latest_sources ?? []}
                onDocsetChange={setSelectedDocset}
                onAsk={handleAsk}
                loading={askLoading}
                strictMode={strictMode}
                statusMessage={askStatusMessage}
              />
              <div className="rounded-3xl border border-slate-200 bg-white/80 p-6 shadow-panel">
                <p className="text-sm font-semibold uppercase tracking-[0.18em] text-slate-500">Available docsets</p>
                <div className="mt-4 space-y-2">
                  {status?.latest_sources?.length ? (
                    status.latest_sources.map((source) => (
                      <button
                        key={source}
                        type="button"
                        onClick={() => setSelectedDocset(source)}
                        className={`block w-full truncate rounded-lg px-2 py-1 text-left text-sm ${
                          selectedDocset === source ? "bg-slate-100 text-slate-950" : "text-slate-600"
                        }`}
                      >
                        {source}
                      </button>
                    ))
                  ) : (
                    <p className="text-sm text-slate-500">No indexed docsets yet.</p>
                  )}
                </div>
              </div>
            </div>
            <div className="space-y-6">
              <AnswerPanel
                request={askRequest}
                response={response}
                loading={askLoading || statusPending}
                error={error}
                statusMessage={askStatusMessage}
              />
            </div>
            <div className="space-y-6 xl:sticky xl:top-8">
              <ActivityPanel entries={askActivityLog} />
              <CitationsPanel citations={response?.citations ?? []} confidence={response?.confidence} />
              <SourcesPanel chunks={response?.retrieved_chunks ?? []} />
            </div>
          </div>
        ) : (
          <div className="grid gap-6 lg:grid-cols-[0.95fr_1.1fr_0.95fr]">
            <div className="space-y-6">
              <IngestForm onSubmit={handleIngest} />
              <div className="rounded-3xl border border-slate-200 bg-white/80 p-6 shadow-panel">
                <p className="text-sm font-semibold uppercase tracking-[0.18em] text-slate-500">Source docsets</p>
                <div className="mt-4 space-y-2">
                  {status?.latest_sources?.length ? (
                    status.latest_sources.map((source) => (
                      <button
                        key={source}
                        type="button"
                        onClick={() => setSelectedDocset(source)}
                        className={`block w-full truncate rounded-lg px-2 py-1 text-left text-sm ${
                          selectedDocset === source ? "bg-slate-100 text-slate-950" : "text-slate-600"
                        }`}
                      >
                        {source}
                      </button>
                    ))
                  ) : (
                    <p className="text-sm text-slate-500">No local crawl snapshots yet.</p>
                  )}
                </div>
              </div>
            </div>
            <IngestionLogPanel logs={ingestionLogs} />
            <div className="rounded-3xl border border-slate-200 bg-white/80 p-6 shadow-panel">
              <p className="text-sm font-semibold uppercase tracking-[0.18em] text-slate-500">Current source</p>
              <p className="mt-4 break-all text-sm leading-6 text-slate-700">
                {selectedDocset || "Select or ingest a docset to inspect it here."}
              </p>
            </div>
          </div>
        )}
      </div>
    </main>
  );
}
