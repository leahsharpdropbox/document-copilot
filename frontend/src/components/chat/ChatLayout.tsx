import { useCallback, useEffect, useMemo, useState } from "react";
import { Outlet, useNavigate, useParams } from "react-router-dom";

import ThreadSidebar from "@/components/chat/ThreadSidebar";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";
import { signOut } from "@/lib/auth";
import type { Thread } from "@/lib/chat-types";

export interface ChatOutletContext {
  refreshThreads: () => Promise<void>;
}

export default function ChatLayout() {
  const navigate = useNavigate();
  const { threadId: threadIdParam } = useParams();
  const activeThreadId = threadIdParam ? Number(threadIdParam) : undefined;

  const [threads, setThreads] = useState<Thread[]>([]);
  const [loading, setLoading] = useState(true);
  const [creating, setCreating] = useState(false);

  const refreshThreads = useCallback(async () => {
    const data = await api.listThreads();
    setThreads(data);
  }, []);

  useEffect(() => {
    let cancelled = false;

    void (async () => {
      try {
        await refreshThreads();
      } catch {
        if (!cancelled) {
          setThreads([]);
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    })();

    return () => {
      cancelled = true;
    };
  }, [refreshThreads]);

  async function handleCreateThread() {
    setCreating(true);
    try {
      const thread = await api.createThread();
      await refreshThreads();
      navigate(`/chat/${thread.id}`);
    } finally {
      setCreating(false);
    }
  }

  const outletContext = useMemo<ChatOutletContext>(
    () => ({ refreshThreads }),
    [refreshThreads],
  );

  return (
    <div className="flex min-h-screen bg-background text-foreground">
      <ThreadSidebar
        threads={threads}
        activeThreadId={activeThreadId}
        loading={loading}
        creating={creating}
        onCreateThread={handleCreateThread}
      />
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center justify-between border-b border-border px-4 py-3">
          <p className="text-sm text-muted-foreground">
            {activeThreadId
              ? `Thread #${activeThreadId}`
              : "Select or start a conversation"}
          </p>
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => signOut().then(() => navigate("/login", { replace: true }))}
          >
            Sign out
          </Button>
        </header>
        <Outlet context={outletContext} />
      </div>
    </div>
  );
}
