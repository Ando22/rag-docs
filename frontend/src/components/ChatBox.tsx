"use client";

import { FormEvent, useState } from "react";
import { LoaderCircle, Sparkles } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { AskMode } from "@/lib/types";

type Props = {
  docset: string | null;
  availableDocsets: string[];
  onDocsetChange: (value: string) => void;
  onAsk: (payload: { question: string; mode: AskMode; language?: string }) => Promise<void>;
  loading: boolean;
  strictMode: boolean;
  statusMessage?: string | null;
};

export function ChatBox({
  docset,
  availableDocsets,
  onDocsetChange,
  onAsk,
  loading,
  strictMode,
  statusMessage,
}: Props) {
  const [question, setQuestion] = useState("");
  const [mode, setMode] = useState<AskMode>("explain");
  const [language, setLanguage] = useState("");

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const nextQuestion = question.trim();
    if (!nextQuestion || !docset) {
      return;
    }
    await onAsk({ question: nextQuestion, mode, language: language.trim() || undefined });
    setQuestion("");
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Ask the docs</CardTitle>
        <CardDescription>
          Questions are answered only from retrieved docs. {strictMode ? "Strict mode is enabled." : ""}
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        {loading ? (
          <div className="flex items-center justify-between gap-3 rounded-2xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-950">
            <div className="flex items-center gap-3">
              <LoaderCircle className="h-4 w-4 animate-spin" />
              <div>
                <p className="font-medium">Processing your question</p>
                <p className="text-xs text-amber-900/80">{statusMessage || "Searching indexed documentation"}</p>
              </div>
            </div>
            <Sparkles className="h-4 w-4 text-amber-700" />
          </div>
        ) : null}
        <form className="space-y-4" onSubmit={handleSubmit}>
          <div className="grid gap-4 sm:grid-cols-3">
            <label className="space-y-2 text-sm text-slate-700">
              <span className="font-medium">Docset</span>
              <select
                value={docset ?? ""}
                onChange={(event) => onDocsetChange(event.target.value)}
                className="flex h-11 w-full rounded-xl border border-input bg-white px-4 py-2 text-sm text-slate-900 shadow-sm outline-none"
              >
                <option value="" disabled>
                  Select a docset
                </option>
                {availableDocsets.map((source) => (
                  <option key={source} value={source}>
                    {source}
                  </option>
                ))}
              </select>
            </label>
            <label className="space-y-2 text-sm text-slate-700">
              <span className="font-medium">Mode</span>
              <select
                value={mode}
                onChange={(event) => setMode(event.target.value as AskMode)}
                className="flex h-11 w-full rounded-xl border border-input bg-white px-4 py-2 text-sm text-slate-900 shadow-sm outline-none"
              >
                <option value="explain">Explain</option>
                <option value="implementation">Implementation</option>
              </select>
            </label>
            <label className="space-y-2 text-sm text-slate-700">
              <span className="font-medium">Language</span>
              <Input value={language} onChange={(event) => setLanguage(event.target.value)} placeholder="python" />
            </label>
          </div>
          <Input
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            placeholder="Implement Stripe webhook verification"
            disabled={loading}
          />
          <Button type="submit" className="sm:min-w-32" disabled={loading || !docset}>
            {loading ? (
              <span className="inline-flex items-center gap-2">
                <LoaderCircle className="h-4 w-4 animate-spin" />
                Asking…
              </span>
            ) : (
              "Ask"
            )}
          </Button>
        </form>
      </CardContent>
    </Card>
  );
}
