"use client";

import { useEffect, useRef } from "react";

import type { UiMessage } from "@/lib/types/chat";
import { MessageBubble } from "./MessageBubble";

interface Props {
  messages: UiMessage[];
}

export function MessageList({ messages }: Props) {
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  if (messages.length === 0) {
    return (
      <div className="flex h-full flex-col items-center justify-center text-center text-slate-500">
        <div className="text-lg font-medium">
          Pregunta cualquier cosa sobre planeación institucional UdeC
        </div>
        <div className="mt-2 max-w-md text-sm">
          La IA está entrenada con los documentos EPIP02–EPIP22 y EPI-PG01
          (procedimientos, programas, formatos, guías). Responde citando los
          fragmentos relevantes con su procedimiento, versión y URL.
        </div>
        <div className="mt-4 grid gap-2 text-xs text-slate-400">
          <span>· ¿cómo se hace la rendición de cuentas?</span>
          <span>· ¿qué formatos necesito para el banco de proyectos?</span>
          <span>· ¿cuál es el procedimiento de espacios físicos?</span>
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-4 py-6">
      {messages.map((m) => (
        <MessageBubble key={m.id} message={m} />
      ))}
      <div ref={endRef} />
    </div>
  );
}
