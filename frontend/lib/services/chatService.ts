// Service de chat: convierte el historial UI ↔ payload del backend.

import { apiRequest } from "./apiClient";
import type { ChatMessage, ChatRequest, ChatResponse } from "../types/chat";

export async function sendChat(
  messages: ChatMessage[],
  options: { topK?: number; signal?: AbortSignal } = {},
): Promise<ChatResponse> {
  const body: ChatRequest = {
    messages,
    top_k: options.topK ?? 5,
  };
  return apiRequest<ChatResponse>("/chat", {
    method: "POST",
    body,
    signal: options.signal,
  });
}
