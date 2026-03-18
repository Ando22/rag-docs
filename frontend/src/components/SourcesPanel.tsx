import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { RetrievedChunk } from "@/lib/types";

type Props = {
  chunks: RetrievedChunk[];
};

export function SourcesPanel({ chunks }: Props) {
  return (
    <Card className="flex h-[420px] flex-col">
      <CardHeader className="pb-4">
        <CardTitle>Retrieved sources</CardTitle>
        <CardDescription>Optional debugging view of the chunks used to answer.</CardDescription>
      </CardHeader>
      <CardContent className="min-h-0 flex-1 overflow-y-auto">
        {chunks.length ? (
          <div className="space-y-3">
            {chunks.map((chunk, index) => (
              <div key={chunk.chunk_id} className="rounded-2xl border border-slate-200 p-4">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <p className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-500">
                      Chunk {index + 1}
                    </p>
                    <p className="mt-2 text-sm font-medium text-slate-900">{chunk.page_title}</p>
                    <p className="mt-1 text-xs text-slate-500">
                      {chunk.heading_breadcrumb.join(" > ") || chunk.section_title}
                    </p>
                  </div>
                  <span className="rounded-full bg-slate-100 px-2 py-1 text-[11px] font-medium text-slate-600">
                    {Math.round(chunk.retrieval_score * 100)}%
                  </span>
                </div>
                <p className="mt-3 text-xs text-slate-400">{chunk.chunk_type} chunk</p>
                <p className="mt-3 line-clamp-5 text-sm leading-6 text-slate-600">{chunk.text}</p>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-sm text-slate-500">No retrieved context yet.</p>
        )}
      </CardContent>
    </Card>
  );
}
