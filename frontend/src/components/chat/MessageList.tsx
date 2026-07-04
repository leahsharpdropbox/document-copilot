import type { UIMessage } from "ai";

import { getMessageText } from "@/lib/chat-utils";

interface MessageListProps {
  messages: UIMessage[];
}

export default function MessageList({ messages }: MessageListProps) {
  if (messages.length === 0) {
    return (
      <div className="flex flex-1 items-center justify-center text-sm text-muted-foreground">
        Send a message to start the conversation.
      </div>
    );
  }

  return (
    <div className="flex flex-1 flex-col gap-4 overflow-y-auto px-4 py-6">
      {messages.map((message) => {
        const isUser = message.role === "user";
        return (
          <div
            key={message.id}
            className={`flex ${isUser ? "justify-end" : "justify-start"}`}
          >
            <div
              className={`max-w-[80%] rounded-2xl px-4 py-3 text-sm leading-6 whitespace-pre-wrap ${
                isUser
                  ? "bg-primary text-primary-foreground"
                  : "border border-border bg-muted text-foreground"
              }`}
            >
              {getMessageText(message)}
            </div>
          </div>
        );
      })}
    </div>
  );
}
