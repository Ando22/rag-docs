import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

type Props = {
  entries: string[];
};

export function ActivityPanel({ entries }: Props) {
  return (
    <Card className="flex h-[240px] flex-col">
      <CardHeader className="pb-4">
        <CardTitle>Activity</CardTitle>
        <CardDescription>Live backend progress while your question is processed.</CardDescription>
      </CardHeader>
      <CardContent className="min-h-0 flex-1 overflow-y-auto">
        {entries.length ? (
          <ul className="space-y-2 text-sm text-slate-600">
            {entries.map((entry, index) => (
              <li key={`${index}-${entry}`} className="flex items-start gap-3 rounded-2xl bg-slate-50 px-3 py-3">
                <span className="mt-1 h-2.5 w-2.5 rounded-full bg-amber-400" />
                <span>{entry}</span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-sm text-slate-500">Ask a question to see the processing timeline.</p>
        )}
      </CardContent>
    </Card>
  );
}
