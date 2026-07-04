import type { Session } from "@supabase/supabase-js";

import { supabase } from "./supabase";

export async function getSession(): Promise<Session | null> {
  const { data } = await supabase.auth.getSession();
  return data.session;
}

export async function signUpWithEmail(
  email: string,
  password: string,
): Promise<{
  session: Session | null;
  user: { id: string; email: string | null } | null;
  error: Error | null;
  needsConfirmation: boolean;
}> {
  const { data, error } = await supabase.auth.signUp({
    email,
    password,
  });

  return {
    session: data.session,
    user: data.user
      ? { id: data.user.id, email: data.user.email ?? null }
      : null,
    error: error ?? null,
    needsConfirmation: data.session === null,
  };
}

export async function signInWithEmail(
  email: string,
  password: string,
): Promise<{
  session: Session | null;
  user: { id: string; email: string | null } | null;
  error: Error | null;
}> {
  const { data, error } = await supabase.auth.signInWithPassword({
    email,
    password,
  });

  return {
    session: data.session,
    user: data.user
      ? { id: data.user.id, email: data.user.email ?? null }
      : null,
    error: error ?? null,
  };
}

export async function signOut(): Promise<void> {
  await supabase.auth.signOut();
}
