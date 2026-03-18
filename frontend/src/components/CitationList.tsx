import { Citation } from "@/lib/types";

type Props = {
  citations: Citation[];
};

export function CitationList({ citations }: Props) {
  if (!citations.length) {
    return <p className="text-sm text-slate-500">No citations available.</p>;
  }

  return (
    <div className="space-y-3">
      {citations.map((citation, index) => (
        <a
          key={`${citation.url}-${citation.section_title}-${index}`}
          href={citation.url}
          target="_blank"
          rel="noreferrer"
          className="block rounded-2xl border border-slate-200 bg-slate-50 p-4 transition hover:border-slate-300 hover:bg-white"
        >
          <div className="flex items-start justify-between gap-4">
            <div>
              <p className="text-sm font-medium text-slate-900">
                [{index + 1}] {citation.page_title}
              </p>
              <p className="mt-1 text-xs text-slate-500">{citation.section_title}</p>
            </div>
            <span className="text-xs text-slate-400">Open</span>
          </div>
          <p className="mt-3 line-clamp-4 text-sm leading-6 text-slate-600">{citation.snippet}</p>
        </a>
      ))}
    </div>
  );
}
