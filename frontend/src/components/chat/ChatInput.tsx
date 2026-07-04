import { useState } from "react";
import type { ChatStatus } from "ai";

import { Button } from "@/components/ui/button";

interface ChatInputProps {
  status: ChatStatus;
  onSend: (text: string) => Promise<void>;
}

export default function ChatInput({ status, onSend }: ChatInputProps) {
  const [input, setInput] = useState("");
  const disabled = status === "submitted" || status === "streaming";

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const text = input.trim();
    if (!text || disabled) {
      return;
    }

    setInput("");
    await onSend(text);
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="border-t border-border bg-background px-4 py-4"
    >
      <div className="mx-auto flex max-w-3xl gap-3">
        <textarea
          value={input}
          onChange={(event) => setInput(event.target.value)}
          placeholder="Ask about a filing…"
          rows={2}
          disabled={disabled}
          className="min-h-11 flex-1 resize-none rounded-xl border border-input bg-transparent px-3 py-2 text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:cursor-not-allowed disabled:opacity-50"
        />
        <Button type="submit" disabled={disabled || input.trim().length === 0}>
          Send
        </Button>
      </div>
    </form>
  );
}
