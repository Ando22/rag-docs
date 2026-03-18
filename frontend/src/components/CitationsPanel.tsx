import { CitationList } from "@/components/CitationList";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Citation } from "@/lib/types";

type Props = {
  citations: Citation[];
  confidence?: number;
};

export function CitationsPanel({ citations, confidence }: Props) {
  return (
    <Card className="flex h-[320px] flex-col">
      <CardHeader className="pb-4">
        <div className="flex items-center justify-between gap-3">
          <div>
            <CardTitle>Citations</CardTitle>
            <CardDescription>Only retrieved documentation pages are cited.</CardDescription>
          </div>
          {typeof confidence === "number" ? (
            <p className="rounded-full bg-slate-100 px-3 py-1 text-xs font-medium text-slate-600">
              {Math.round(confidence * 100)}% confidence
            </p>
          ) : null}
        </div>
      </CardHeader>
      <CardContent className="min-h-0 flex-1 overflow-y-auto">
        <CitationList citations={citations} />
      </CardContent>
    </Card>
  );
}
