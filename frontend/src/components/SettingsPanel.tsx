"use client";

import { Settings2 } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
  SheetTrigger,
} from "@/components/ui/sheet";

type Props = {
  apiBaseUrl: string;
  topK: number;
  strictMode: boolean;
  onApiBaseUrlChange: (value: string) => void;
  onTopKChange: (value: number) => void;
  onStrictModeChange: (value: boolean) => void;
};

export function SettingsPanel({
  apiBaseUrl,
  topK,
  strictMode,
  onApiBaseUrlChange,
  onTopKChange,
  onStrictModeChange,
}: Props) {
  return (
    <Sheet>
      <SheetTrigger asChild>
        <Button variant="outline" size="sm">
          <Settings2 className="mr-2 h-4 w-4" />
          Settings
        </Button>
      </SheetTrigger>
      <SheetContent>
        <SheetHeader>
          <SheetTitle>Client settings</SheetTitle>
          <SheetDescription>The frontend stays thin and only talks to the backend API.</SheetDescription>
        </SheetHeader>
        <div className="mt-8 space-y-6">
          <div className="space-y-2">
            <label className="text-sm font-medium text-slate-900">API base URL</label>
            <Input value={apiBaseUrl} onChange={(event) => onApiBaseUrlChange(event.target.value)} />
          </div>
          <div className="space-y-2">
            <label className="text-sm font-medium text-slate-900">Top K retrieval</label>
            <Input
              type="number"
              min={1}
              max={20}
              value={topK}
              onChange={(event) => {
                const next = Number(event.target.value);
                if (Number.isFinite(next)) {
                  onTopKChange(Math.min(20, Math.max(1, next)));
                }
              }}
            />
          </div>
          <label className="flex items-center gap-3 text-sm font-medium text-slate-900">
            <input
              type="checkbox"
              checked={strictMode}
              onChange={(event) => onStrictModeChange(event.target.checked)}
              className="h-4 w-4 rounded border-slate-300"
            />
            Enable strict mode refusals
          </label>
        </div>
      </SheetContent>
    </Sheet>
  );
}
