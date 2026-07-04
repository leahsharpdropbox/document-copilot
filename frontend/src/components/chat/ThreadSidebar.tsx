import { Link } from "react-router-dom";

import { Button } from "@/components/ui/button";
import type { Thread } from "@/lib/chat-types";

interface ThreadSidebarProps {
  threads: Thread[];
  activeThreadId?: number;
  loading: boolean;
  creating: boolean;
  onCreateThread: () => void;
}

export default function ThreadSidebar({
  threads,
  activeThreadId,
  loading,
  creating,
  onCreateThread,
}: ThreadSidebarProps) {
  return (
    <aside className="flex w-72 shrink-0 flex-col border-r border-border bg-muted/30">
      <div className="border-b border-border p-4">
        <div className="mb-3 flex items-center justify-between gap-2">
          <h1 className="text-lg font-semibold">Document Copilot</h1>
        </div>
        <Button
          type="button"
          className="w-full"
          onClick={onCreateThread}
          disabled={creating}
        >
          {creating ? "Creating…" : "New chat"}
        </Button>
      </div>

      <div className="flex-1 overflow-y-auto p-2">
        {loading ? (
          <p className="px-2 py-3 text-sm text-muted-foreground">
            Loading conversations…
          </p>
        ) : threads.length === 0 ? (
          <p className="px-2 py-3 text-sm text-muted-foreground">
            No conversations yet.
          </p>
        ) : (
          <ul className="space-y-1">
            {threads.map((thread) => {
              const active = thread.id === activeThreadId;
              return (
                <li key={thread.id}>
                  <Link
                    to={`/chat/${thread.id}`}
                    className={`block rounded-lg px-3 py-2 text-sm transition-colors ${
                      active
                        ? "bg-primary text-primary-foreground"
                        : "text-foreground hover:bg-muted"
                    }`}
                  >
                    <span className="line-clamp-2">{thread.title}</span>
                  </Link>
                </li>
              );
            })}
          </ul>
        )}
      </div>
    </aside>
  );
}
