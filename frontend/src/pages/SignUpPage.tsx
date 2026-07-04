import { useState, useEffect } from "react";
import type { FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { getSession, signUpWithEmail } from "../lib/auth";

export default function SignUpPage() {
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [checkingSession, setCheckingSession] = useState(true);
  const [needsConfirmation, setNeedsConfirmation] = useState(false);

  useEffect(() => {
    getSession().then((session) => {
      if (session) {
        navigate("/", { replace: true });
      } else {
        setCheckingSession(false);
      }
    });
  }, [navigate]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setLoading(true);

    const { error, needsConfirmation } = await signUpWithEmail(email, password);
    setLoading(false);

    if (error) {
      setError(error.message);
      return;
    }

    setNeedsConfirmation(needsConfirmation);

    if (!needsConfirmation) {
      navigate("/", { replace: true });
    }
  }

  if (checkingSession) {
    return <div>Checking session…</div>;
  }

  if (needsConfirmation) {
    return (
      <main>
        <h1>Confirm your email</h1>
        <p>
          We sent a confirmation email — follow the link to complete sign up.
        </p>
        <p>
          Return to <Link to="/login">log in</Link> after confirming your email.
        </p>
      </main>
    );
  }

  return (
    <main>
      <h1>Sign up</h1>
      <form onSubmit={handleSubmit}>
        <label>
          Email
          <input
            type="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            required
          />
        </label>
        <label>
          Password
          <input
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            required
            minLength={6}
          />
        </label>
        <button type="submit" disabled={loading}>
          {loading ? "Creating…" : "Create account"}
        </button>
      </form>
      {error ? <p className="error">{error}</p> : null}
      <p>
        Already have an account? <Link to="/login">Log in</Link>
      </p>
    </main>
  );
}
