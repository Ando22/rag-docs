"use client";

import { createContext, ReactNode, useCallback, useContext, useMemo, useState } from "react";

import { cn } from "@/lib/utils";

type ToastLevel = "info" | "error";

type ToastItem = {
  id: string;
  title: string;
  message: string;
  level: ToastLevel;
};

type ToastContextValue = {
  pushToast: (toast: Omit<ToastItem, "id">) => void;
};

const ToastContext = createContext<ToastContextValue | null>(null);

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<ToastItem[]>([]);

  const removeToast = useCallback((id: string) => {
    setToasts((current) => current.filter((toast) => toast.id !== id));
  }, []);

  const pushToast = useCallback(
    (toast: Omit<ToastItem, "id">) => {
      const id = crypto.randomUUID();
      setToasts((current) => [...current, { id, ...toast }]);
      window.setTimeout(() => removeToast(id), toast.level === "error" ? 12000 : 8000);
    },
    [removeToast],
  );

  const value = useMemo(() => ({ pushToast }), [pushToast]);

  return (
    <ToastContext.Provider value={value}>
      {children}
      <div className="pointer-events-none fixed right-4 top-4 z-50 flex w-full max-w-sm flex-col gap-3">
        {toasts.map((toast) => (
          <div
            key={toast.id}
            className={cn(
              "pointer-events-auto rounded-2xl border px-4 py-3 shadow-panel backdrop-blur",
              toast.level === "error"
                ? "border-rose-200 bg-rose-50/95 text-rose-800"
                : "border-slate-200 bg-white/95 text-slate-800",
            )}
          >
            <p className="text-xs font-semibold uppercase tracking-[0.18em]">{toast.title}</p>
            <p className="mt-2 text-sm leading-6">{toast.message}</p>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast() {
  const context = useContext(ToastContext);
  if (!context) {
    throw new Error("useToast must be used inside ToastProvider");
  }
  return context;
}
