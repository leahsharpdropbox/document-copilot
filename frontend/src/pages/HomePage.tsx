import { useEffect, useState } from "react";
import { Navigate } from "react-router-dom";

import { api } from "../lib/api";
import { getSession, signOut } from "../lib/auth";

interface MeResponse {
  id: string;
  email: string;
}

export default function HomePage() {
  const [sessionChecked, setSessionChecked] = useState(false);
  const [authenticated, setAuthenticated] = useState(false);
  const [user, setUser] = useState<MeResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function load() {
      const session = await getSession();
      if (!session) {
        setAuthenticated(false);
        setSessionChecked(true);
        return;
      }

      try {
        const me = await api.get<MeResponse>("/me");
        setUser(me);
        setAuthenticated(true);
      } catch (err) {
        setError((err as Error).message);
        setAuthenticated(false);
      } finally {
        setSessionChecked(true);
      }
    }

    load();
  }, []);

  if (!sessionChecked) {
    return <div>Loading…</div>;
  }

  if (!authenticated) {
    return <Navigate to="/login" replace />;
  }

  return (
    <main>
      <h1>Welcome</h1>
      <p>You are signed in.</p>
      {user ? (
        <div>
          <p>
            <strong>ID:</strong> {user.id}
          </p>
          <p>
            <strong>Email:</strong> {user.email}
          </p>
        </div>
      ) : null}
      {error ? <p className="error">{error}</p> : null}
      <button
        type="button"
        onClick={() => signOut().then(() => window.location.replace("/login"))}
      >
        Sign out
      </button>
    </main>
  );
}
