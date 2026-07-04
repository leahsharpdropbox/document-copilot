/**
 * Typed API client built on top of http.ts.
 * Provides convenience methods for GET, POST, PUT, PATCH, DELETE.
 */

import type { ChatUIMessage, Thread } from "./chat-types";
import { request, ApiError } from "./http";

export interface ApiResponse<T> {
  data?: T;
  error?: ApiError;
}

class Api {
  async get<T>(path: string): Promise<T> {
    return request<T>(path, {
      method: "GET",
    });
  }

  async post<T>(path: string, body?: unknown): Promise<T> {
    return request<T>(path, {
      method: "POST",
      body: body ? JSON.stringify(body) : undefined,
    });
  }

  async put<T>(path: string, body?: unknown): Promise<T> {
    return request<T>(path, {
      method: "PUT",
      body: body ? JSON.stringify(body) : undefined,
    });
  }

  async patch<T>(path: string, body?: unknown): Promise<T> {
    return request<T>(path, {
      method: "PATCH",
      body: body ? JSON.stringify(body) : undefined,
    });
  }

  async delete<T>(path: string): Promise<T> {
    return request<T>(path, {
      method: "DELETE",
    });
  }

  listThreads(): Promise<Thread[]> {
    return this.get<Thread[]>("/chat/threads");
  }

  createThread(title?: string): Promise<Thread> {
    return this.post<Thread>("/chat/threads", title ? { title } : {});
  }

  getThreadMessages(threadId: number): Promise<ChatUIMessage[]> {
    return this.get<ChatUIMessage[]>(`/chat/threads/${threadId}/messages`);
  }
}

export const api = new Api();
