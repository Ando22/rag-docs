import { LoaderCircle } from "lucide-react";

import { CodeExampleBlock } from "@/components/CodeExampleBlock";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { AskResponse } from "@/lib/types";

type AskRequestSummary = {
  question: string;
  mode: "explain" | "implementation";
  language?: string;
  docset?: string | null;
};

type Props = {
  request: AskRequestSummary | null;
  response: AskResponse | null;
  loading: boolean;
  error: string | null;
  statusMessage?: string | null;
};

export function AnswerPanel({ request, response, loading, error, statusMessage }: Props) {
  return (
    <Card className="min-h-[640px]">
      <CardHeader>
        <CardTitle>Answer</CardTitle>
        <CardDescription>Grounded responses from indexed documentation only.</CardDescription>
      </CardHeader>
      <CardContent className="space-y-6">
        {request ? (
          <div className="ml-auto max-w-[100%] rounded-2xl bg-slate-950 px-5 py-4 text-sm text-white">
            <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-300">You asked</p>
            <p className="mt-2 whitespace-pre-wrap leading-7">{request.question}</p>
            <div className="mt-3 flex flex-wrap gap-2 text-[11px] text-slate-300">
              <span className="rounded-full bg-white/10 px-2 py-1">{request.mode}</span>
              {request.language ? <span className="rounded-full bg-white/10 px-2 py-1">{request.language}</span> : null}
              {request.docset ? <span className="rounded-full bg-white/10 px-2 py-1">{request.docset}</span> : null}
            </div>
          </div>
        ) : null}
        {loading ? (
          <div className="rounded-2xl border border-slate-200 bg-slate-50 p-5">
            <div className="flex items-center gap-3 text-slate-700">
              <LoaderCircle className="h-4 w-4 animate-spin" />
              <div>
                <p className="text-sm font-medium">Working through the indexed documentation</p>
                <p className="text-xs text-slate-500">{statusMessage || "Searching indexed docs…"}</p>
              </div>
            </div>
            <div className="mt-4 space-y-3">
              <div className="h-3 w-3/4 rounded-full bg-slate-200 docsrag-pulse" />
              <div className="h-3 w-full rounded-full bg-slate-200 docsrag-pulse" />
              <div className="h-3 w-5/6 rounded-full bg-slate-200 docsrag-pulse" />
            </div>
          </div>
        ) : null}
        {error ? <p className="text-sm text-rose-600">{error}</p> : null}
        {!loading && !error && !response ? (
          <p className="text-sm leading-6 text-slate-500">
            Ask a question after indexing a documentation site. Answers always include citations.
          </p>
        ) : null}
        {response ? (
          <>
            <div className="rounded-2xl bg-slate-50 p-5">
              <p className="whitespace-pre-wrap text-sm leading-7 text-slate-900">{response.answer}</p>
            </div>
            {response.implementation_steps.length ? (
              <div className="space-y-3">
                <h3 className="text-sm font-semibold uppercase tracking-[0.18em] text-slate-500">
                  Implementation steps
                </h3>
                <ol className="space-y-2">
                  {response.implementation_steps.map((step, index) => (
                    <li key={`${index}-${step}`} className="rounded-2xl bg-slate-50 px-4 py-3 text-sm text-slate-700">
                      <span className="mr-2 font-semibold text-slate-950">{index + 1}.</span>
                      {step}
                    </li>
                  ))}
                </ol>
              </div>
            ) : null}
            {response.code_examples.length ? (
              <div className="space-y-3">
                <h3 className="text-sm font-semibold uppercase tracking-[0.18em] text-slate-500">Code examples</h3>
                <div className="space-y-3">
                  {response.code_examples.map((example, index) => (
                    <CodeExampleBlock key={`${example.source_url}-${index}`} example={example} />
                  ))}
                </div>
              </div>
            ) : null}
          </>
        ) : null}
      </CardContent>
    </Card>
  );
}
