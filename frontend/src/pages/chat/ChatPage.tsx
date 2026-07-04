import { useChat } from "@ai-sdk/react";
import { DefaultChatTransport, type UIMessage } from "ai";
import { useEffect, useMemo, useState } from "react";
import { useOutletContext, useParams } from "react-router-dom";

import ChatInput from "@/components/chat/ChatInput";
import MessageList from "@/components/chat/MessageList";
import StreamingIndicator from "@/components/chat/StreamingIndicator";
import type { ChatOutletContext } from "@/components/chat/ChatLayout";
import { api } from "@/lib/api";
import { getSession } from "@/lib/auth";
import type { ChatUIMessage } from "@/lib/chat-types";
import { env } from "@/lib/env";

function toUiMessages(messages: ChatUIMessage[]): UIMessage[] {
  return messages.map((message) => ({
    id: message.id,
    role: message.role,
    parts: message.parts,
  }));
}

function ChatThreadPanel({
  threadId,
  initialMessages,
  onThreadsChange,
}: {
  threadId: number;
  initialMessages: UIMessage[];
  onThreadsChange: () => Promise<void>;
}) {
  const transport = useMemo(
    () =>
      new DefaultChatTransport({
        api: `${env.VITE_API_BASE_URL}/chat/stream`,
        headers: async () => {
          const session = await getSession();
          if (!session?.access_token) {
            throw new Error("Not authenticated");
          }
          return { Authorization: `Bearer ${session.access_token}` };
        },
        body: () => ({ threadId }),
      }),
    [threadId],
  );

  const { messages, sendMessage, status, error } = useChat({
    id: String(threadId),
    messages: initialMessages,
    transport,
    onFinish: () => {
      void onThreadsChange();
    },
  });

  return (
    <>
      <MessageList messages={messages} />
      <StreamingIndicator status={status} />
      {error ? (
        <p className="px-4 pb-2 text-sm text-destructive">{error.message}</p>
      ) : null}
      <ChatInput
        status={status}
        onSend={async (text) => {
          await sendMessage({ text });
        }}
      />
    </>
  );
}

function LoadedChatThread({ threadId }: { threadId: number }) {
  const { refreshThreads } = useOutletContext<ChatOutletContext>();
  const [initialMessages, setInitialMessages] = useState<UIMessage[] | null>(
    null,
  );
  const [loadError, setLoadError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    void (async () => {
      try {
        const messages = await api.getThreadMessages(threadId);
        if (!cancelled) {
          setInitialMessages(toUiMessages(messages));
        }
      } catch (error) {
        if (!cancelled) {
          setLoadError((error as Error).message);
        }
      }
    })();

    return () => {
      cancelled = true;
    };
  }, [threadId]);

  if (loadError) {
    return (
      <div className="flex flex-1 items-center justify-center px-4 text-sm text-destructive">
        {loadError}
      </div>
    );
  }

  if (initialMessages === null) {
    return (
      <div className="flex flex-1 items-center justify-center text-sm text-muted-foreground">
        Loading conversation…
      </div>
    );
  }

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <ChatThreadPanel
        threadId={threadId}
        initialMessages={initialMessages}
        onThreadsChange={refreshThreads}
      />
    </div>
  );
}

export default function ChatPage() {
  const { threadId: threadIdParam } = useParams();
  const threadId = Number(threadIdParam);

  if (!Number.isFinite(threadId)) {
    return (
      <div className="flex flex-1 items-center justify-center text-sm text-muted-foreground">
        Invalid conversation.
      </div>
    );
  }

  return <LoadedChatThread key={threadId} threadId={threadId} />;
}
