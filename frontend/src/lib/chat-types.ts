export interface Thread {
  id: number;
  title: string;
  created_at: string;
}

export interface ChatTextPart {
  type: "text";
  text: string;
}

export interface ChatUIMessage {
  id: string;
  role: "user" | "assistant" | "system";
  parts: ChatTextPart[];
}
