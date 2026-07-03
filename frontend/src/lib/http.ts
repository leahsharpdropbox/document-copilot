/**
 * HTTP client with Supabase bearer token injection.
 * Base URL and error handling are managed here.
 */

import { env } from "./env";
import { supabase } from "./supabase";

export type ApiErrorType = "network" | "http" | "unknown";

export class ApiError extends Error {
  public status: number | null;
  public type: ApiErrorType;

  constructor(
    status: number | null,
    message: string,
    type: ApiErrorType = "unknown",
  ) {
    super(message);
    this.name = "ApiError";

    this.status = status;
    this.type = type;
  }

  get isNetworkError(): boolean {
    return this.type === "network";
  }
}

async function getBearerToken(): Promise<string | null> {
  const {
    data: { session },
  } = await supabase.auth.getSession();
  return session?.access_token || null;
}

export async function fetchWithAuth(
  path: string,
  options: RequestInit = {},
): Promise<Response> {
  const url = new URL(path, env.VITE_API_BASE_URL).toString();

  const token = await getBearerToken();
  const headers = new Headers(options.headers || {});

  // Inject bearer token if available
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  // Ensure JSON content type for requests with body
  if (options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  try {
    const response = await fetch(url, {
      ...options,
      headers,
    });

    return response;
  } catch (error) {
    // Network error
    if (error instanceof TypeError) {
      throw new ApiError(
        null,
        `Network error: ${(error as Error).message}`,
        "network",
      );
    }
    throw error;
  }
}

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const body = await response.text();
    let detail = `HTTP ${response.status}`;
    try {
      const json = JSON.parse(body);
      detail = json.detail || detail;
    } catch {
      // Ignore parse errors
    }
    throw new ApiError(response.status, detail, "http");
  }

  const text = await response.text();
  if (!text) return undefined as T;

  try {
    return JSON.parse(text);
  } catch {
    throw new ApiError(200, "Failed to parse JSON response", "unknown");
  }
}

export async function request<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const response = await fetchWithAuth(path, options);
  return handleResponse<T>(response);
}
