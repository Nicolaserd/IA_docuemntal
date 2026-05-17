// Una burbuja de mensaje (usuario o asistente). El asistente, además del
// texto, lista las fuentes recuperadas.

import type { UiMessage } from "@/lib/types/chat";
import { SourceCard } from "./SourceCard";

interface Props {
  message: UiMessage;
}

export function MessageBubble({ message }: Props) {
  const isUser = message.role === "user";
  const isSending = message.status === "sending";
  const isError = message.status === "error";

  return (
    <div className={`flex w-full ${isUser ? "justify-end" : "justify-start"}`}>
      <div
        className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm leading-relaxed shadow-sm ${
          isUser
            ? "bg-brand-600 text-white"
            : "bg-white text-slate-800 border border-slate-200"
        }`}
      >
        {!isUser && (
          <div className="mb-1 flex items-center gap-2 text-xs">
            <span className="font-semibold text-slate-600">IA</span>
            {message.inDomain === false && (
              <span className="rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-medium text-amber-800">
                fuera de dominio
              </span>
            )}
            {message.inDomain === true && (
              <span className="rounded bg-emerald-100 px-1.5 py-0.5 text-[10px] font-medium text-emerald-800">
                in-domain
              </span>
            )}
          </div>
        )}

        {isSending && (
          <div className="flex items-center gap-1 text-slate-500">
            <span className="h-2 w-2 animate-bounce rounded-full bg-slate-400 [animation-delay:-0.3s]" />
            <span className="h-2 w-2 animate-bounce rounded-full bg-slate-400 [animation-delay:-0.15s]" />
            <span className="h-2 w-2 animate-bounce rounded-full bg-slate-400" />
          </div>
        )}

        {isError && (
          <div className="text-rose-600">
            <div className="font-medium">Error al consultar el backend</div>
            <div className="mt-1 font-mono text-xs">{message.error}</div>
          </div>
        )}

        {!isSending && !isError && (
          <div className="whitespace-pre-wrap">{message.text}</div>
        )}

        {!isUser && message.note && (
          <div className="mt-2 text-xs italic text-slate-500">
            {message.note}
          </div>
        )}

        {!isUser && message.hits && message.hits.length > 0 && (
          <div className="mt-3 space-y-2">
            <div className="text-xs font-medium text-slate-600">
              Fuentes ({message.hits.length})
            </div>
            <div className="grid gap-2">
              {message.hits.map((h, idx) => (
                <SourceCard
                  key={`${h.source_file}-${h.chunk_index}-${idx}`}
                  hit={h}
                  rank={idx + 1}
                />
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
