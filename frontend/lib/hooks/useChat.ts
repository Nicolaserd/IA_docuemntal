// Hook React que encapsula el estado del chat: lista de mensajes,
// "enviar pregunta", manejo de errores y cancelación de requests
// in-flight (si el usuario manda otra antes de que la primera responda).

"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { sendChat } from "../services/chatService";
import { ApiError } from "../services/apiClient";
import type { ChatMessage, UiMessage } from "../types/chat";

function uid(): string {
  return `m_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`;
}

export interface UseChatOptions {
  topK?: number;
}

export interface UseChatResult {
  messages: UiMessage[];
  isLoading: boolean;
  send: (text: string) => Promise<void>;
  reset: () => void;
  lastError: string | null;
}

export function useChat(options: UseChatOptions = {}): UseChatResult {
  const { topK = 5 } = options;
  const [messages, setMessages] = useState<UiMessage[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [lastError, setLastError] = useState<string | null>(null);
  const inFlightCtrl = useRef<AbortController | null>(null);

  // Snapshot síncrono del state, para leer dentro del send sin depender
  // del callback batched de setState (React 18 puede retrasarlo y dejar
  // `history` vacío justo cuando se manda al backend → 422).
  const messagesRef = useRef<UiMessage[]>([]);
  useEffect(() => {
    messagesRef.current = messages;
  }, [messages]);

  const send = useCallback(
    async (text: string) => {
      const trimmed = text.trim();
      if (!trimmed) return;

      // cancela el request anterior si sigue vivo
      inFlightCtrl.current?.abort();
      const controller = new AbortController();
      inFlightCtrl.current = controller;

      const userMsg: UiMessage = {
        id: uid(),
        role: "user",
        text: trimmed,
        status: "ok",
      };
      const placeholder: UiMessage = {
        id: uid(),
        role: "assistant",
        text: "",
        status: "sending",
      };

      // Historial completo para el backend: mensajes "buenos" previos + el nuevo.
      // Excluimos placeholders y mensajes con error.
      const history: ChatMessage[] = [
        ...messagesRef.current
          .filter((m) => m.status === "ok" && m.text.length > 0)
          .map((m) => ({ role: m.role, text: m.text })),
        { role: "user" as const, text: trimmed },
      ];

      setMessages((prev) => [...prev, userMsg, placeholder]);
      setIsLoading(true);
      setLastError(null);

      try {
        const res = await sendChat(history, { topK, signal: controller.signal });
        setMessages((prev) =>
          prev.map((m) =>
            m.id === placeholder.id
              ? {
                  ...m,
                  text: res.reply,
                  status: "ok",
                  hits: res.hits,
                  inDomain: res.in_domain,
                  note: res.note,
                }
              : m,
          ),
        );
      } catch (err) {
        if (controller.signal.aborted) {
          // request cancelado por una nueva pregunta — quitamos el placeholder
          setMessages((prev) => prev.filter((m) => m.id !== placeholder.id));
          return;
        }
        const detail =
          err instanceof ApiError
            ? `${err.status}: ${err.message}`
            : err instanceof Error
              ? err.message
              : "Error desconocido";
        setLastError(detail);
        setMessages((prev) =>
          prev.map((m) =>
            m.id === placeholder.id
              ? { ...m, status: "error", text: "", error: detail }
              : m,
          ),
        );
      } finally {
        if (inFlightCtrl.current === controller) {
          inFlightCtrl.current = null;
        }
        setIsLoading(false);
      }
    },
    [topK],
  );

  const reset = useCallback(() => {
    inFlightCtrl.current?.abort();
    inFlightCtrl.current = null;
    setMessages([]);
    setLastError(null);
    setIsLoading(false);
  }, []);

  return { messages, isLoading, send, reset, lastError };
}
