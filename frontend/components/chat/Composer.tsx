"use client";

import { useCallback, useRef, useState, type KeyboardEvent } from "react";

import { Button } from "../ui/Button";
import { TextArea } from "../ui/TextArea";

interface Props {
  onSend: (text: string) => void;
  disabled?: boolean;
}

export function Composer({ onSend, disabled }: Props) {
  const [text, setText] = useState("");
  const taRef = useRef<HTMLTextAreaElement>(null);

  const submit = useCallback(() => {
    const value = text.trim();
    if (!value || disabled) return;
    onSend(value);
    setText("");
    taRef.current?.focus();
  }, [text, disabled, onSend]);

  const onKeyDown = useCallback(
    (e: KeyboardEvent<HTMLTextAreaElement>) => {
      // Enter envía, Shift+Enter inserta salto de línea
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        submit();
      }
    },
    [submit],
  );

  return (
    <div className="flex items-end gap-2 border-t border-slate-200 bg-white p-3">
      <TextArea
        ref={taRef}
        rows={2}
        placeholder="Escribe tu pregunta. Enter para enviar, Shift+Enter para nueva línea."
        value={text}
        onChange={(e) => setText(e.target.value)}
        onKeyDown={onKeyDown}
        disabled={disabled}
      />
      <Button onClick={submit} disabled={disabled || text.trim().length === 0}>
        Enviar
      </Button>
    </div>
  );
}
