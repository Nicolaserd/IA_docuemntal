"use client";

import { useEffect, useState } from "react";

import { getHealth, getStats } from "@/lib/services/adminService";
import type { AdminStats } from "@/lib/types/chat";
import { Button } from "../ui/Button";

interface Props {
  onReset: () => void;
}

export function ChatHeader({ onReset }: Props) {
  const [stats, setStats] = useState<AdminStats | null>(null);
  const [healthy, setHealthy] = useState<boolean | null>(null);

  useEffect(() => {
    const ctrl = new AbortController();
    (async () => {
      try {
        await getHealth(ctrl.signal);
        setHealthy(true);
      } catch {
        setHealthy(false);
      }
      try {
        const s = await getStats(ctrl.signal);
        setStats(s);
      } catch {
        setStats(null);
      }
    })();
    return () => ctrl.abort();
  }, []);

  return (
    <header className="flex items-center justify-between border-b border-slate-200 bg-white px-4 py-3">
      <div>
        <div className="flex items-center gap-2">
          <h1 className="text-base font-semibold text-slate-900">
            UdeC Planeación · IA
          </h1>
          <StatusDot ok={healthy} />
        </div>
        <div className="mt-0.5 text-xs text-slate-500">
          {stats
            ? `${stats.num_chunks} chunks · ${stats.num_documents} documentos · ${stats.trained ? "modelo entrenado" : "modelo NO entrenado"}`
            : "consultando estado del backend…"}
        </div>
      </div>
      <Button variant="ghost" onClick={onReset}>
        Nueva conversación
      </Button>
    </header>
  );
}

function StatusDot({ ok }: { ok: boolean | null }) {
  const color =
    ok === null
      ? "bg-slate-300"
      : ok
        ? "bg-emerald-500"
        : "bg-rose-500";
  const label = ok === null ? "..." : ok ? "online" : "offline";
  return (
    <span
      title={`backend ${label}`}
      className={`inline-block h-2 w-2 rounded-full ${color}`}
    />
  );
}
