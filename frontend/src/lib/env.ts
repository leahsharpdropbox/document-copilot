/**
 * Frontend environment configuration.
 * Single source of truth for all environment variables.
 * Validates required vars at boot; fails fast if any are missing.
 */

interface Env {
  VITE_API_BASE_URL: string;
  VITE_SUPABASE_URL: string;
  VITE_SUPABASE_ANON_KEY: string;
}

function getEnv(): Env {
  const apiBaseUrl = import.meta.env.VITE_API_BASE_URL;
  const supabaseUrl = import.meta.env.VITE_SUPABASE_URL;
  const supabaseAnonKey = import.meta.env.VITE_SUPABASE_ANON_KEY;

  const missing: string[] = [];
  if (!apiBaseUrl) missing.push("VITE_API_BASE_URL");
  if (!supabaseUrl) missing.push("VITE_SUPABASE_URL");
  if (!supabaseAnonKey) missing.push("VITE_SUPABASE_ANON_KEY");

  if (missing.length > 0) {
    throw new Error(
      `Missing required environment variables: ${missing.join(", ")}. ` +
        `Create a .env.local file with these values.`,
    );
  }

  return {
    VITE_API_BASE_URL: apiBaseUrl,
    VITE_SUPABASE_URL: supabaseUrl,
    VITE_SUPABASE_ANON_KEY: supabaseAnonKey,
  };
}

export const env = getEnv();
