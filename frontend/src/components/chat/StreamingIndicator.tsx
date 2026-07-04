import type { ChatStatus } from "ai";

interface StreamingIndicatorProps {
  status: ChatStatus;
}

export default function StreamingIndicator({ status }: StreamingIndicatorProps) {
  if (status !== "submitted" && status !== "streaming") {
    return null;
  }

  return (
    <div className="px-4 pb-2 text-sm text-muted-foreground">
      {status === "submitted" ? "Sending…" : "Assistant is responding…"}
    </div>
  );
}
