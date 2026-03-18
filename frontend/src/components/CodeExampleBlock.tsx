"use client";

import { useState } from "react";

import { ChevronDown, ChevronUp } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { CodeExample } from "@/lib/types";

type Props = {
  example: CodeExample;
};

const MAX_VISIBLE_LINES = 12;

export function CodeExampleBlock({ example }: Props) {
  const [expanded, setExpanded] = useState(false);
  const lines = example.code.split("\n");
  const isLong = lines.length > MAX_VISIBLE_LINES;
  const visibleCode = !isLong || expanded ? example.code : lines.slice(0, MAX_VISIBLE_LINES).join("\n");

  if ((example.code || "").trim().length < 12) {
    return null;
  }

  return (
    <div className="overflow-hidden rounded-2xl border border-slate-200 bg-slate-950 text-slate-100 shadow-sm">
      <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-800 px-4 py-3">
        <div className="space-y-2">
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant="secondary" className="border-slate-700 bg-slate-900 text-slate-200">
              {example.language || "text"}
            </Badge>
            {example.title ? <p className="text-sm font-semibold text-white">{example.title}</p> : null}
          </div>
          <p className="text-xs text-slate-400">
            {example.page_title} / {example.section_title}
          </p>
        </div>
        <a href={example.source_url} target="_blank" rel="noreferrer" className="text-xs text-slate-300 underline-offset-2 hover:underline">
          View source
        </a>
      </div>
      <pre className="overflow-x-auto p-4 text-sm leading-6">
        <code>{visibleCode}</code>
      </pre>
      {isLong ? (
        <div className="border-t border-slate-800 px-4 py-3">
          <Button
            type="button"
            variant="ghost"
            className="h-auto px-0 text-xs text-slate-300 hover:bg-transparent hover:text-white"
            onClick={() => setExpanded((value) => !value)}
          >
            {expanded ? <ChevronUp className="mr-2 h-4 w-4" /> : <ChevronDown className="mr-2 h-4 w-4" />}
            {expanded ? "Collapse example" : `Expand example (${lines.length} lines)`}
          </Button>
        </div>
      ) : null}
    </div>
  );
}
