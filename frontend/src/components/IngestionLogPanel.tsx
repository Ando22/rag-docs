import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { IngestionLog } from "@/lib/types";

type Props = {
  logs: IngestionLog[];
};

export function IngestionLogPanel({ logs }: Props) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Ingestion logs</CardTitle>
        <CardDescription>Backend crawl, chunking, embedding, and persistence logs.</CardDescription>
      </CardHeader>
      <CardContent>
        {logs.length ? (
          <div className="space-y-2">
            {logs.map((log, index) => (
              <div
                key={`${log.timestamp}-${index}`}
                className={`rounded-2xl px-4 py-3 text-sm ${
                  log.level === "error" ? "bg-rose-50 text-rose-700" : "bg-slate-50 text-slate-700"
                }`}
              >
                <p className="font-medium uppercase tracking-[0.16em]">{log.level}</p>
                <p className="mt-1 leading-6">{log.message}</p>
                <p className="mt-1 text-xs opacity-70">{new Date(log.timestamp).toLocaleString()}</p>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-sm text-slate-500">No ingestion logs yet.</p>
        )}
      </CardContent>
    </Card>
  );
}
