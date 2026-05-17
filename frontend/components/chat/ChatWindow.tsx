"use client";

import { useChat } from "@/lib/hooks/useChat";
import { ChatHeader } from "./ChatHeader";
import { Composer } from "./Composer";
import { MessageList } from "./MessageList";

export function ChatWindow() {
  const { messages, isLoading, send, reset, lastError } = useChat({ topK: 5 });

  return (
    <div className="mx-auto flex h-screen max-w-3xl flex-col bg-slate-50">
      <ChatHeader onReset={reset} />
      <main className="flex-1 overflow-y-auto px-4">
        <MessageList messages={messages} />
      </main>
      {lastError && (
        <div className="border-t border-rose-200 bg-rose-50 px-4 py-2 text-xs text-rose-700">
          {lastError}
        </div>
      )}
      <Composer onSend={send} disabled={isLoading} />
    </div>
  );
}
