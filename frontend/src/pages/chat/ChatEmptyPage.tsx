export default function ChatEmptyPage() {
  return (
    <div className="flex flex-1 flex-col items-center justify-center gap-4 px-4 text-center">
      <div className="max-w-md space-y-2">
        <h2 className="text-2xl font-semibold">Start a conversation</h2>
        <p className="text-sm text-muted-foreground">
          Select an existing chat from the sidebar or click New chat to begin.
        </p>
      </div>
    </div>
  );
}
