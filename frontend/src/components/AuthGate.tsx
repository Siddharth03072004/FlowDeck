"use client";

import { useEffect, useState, type FormEvent } from "react";
import { KanbanBoard } from "@/components/KanbanBoard";

type AuthState = "checking" | "signed-out" | "signed-in";
type AuthMode = "sign-in" | "sign-up";

export const AuthGate = () => {
  const [authState, setAuthState] = useState<AuthState>("checking");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [authMode, setAuthMode] = useState<AuthMode>("sign-in");
  const [error, setError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    let isMounted = true;

    const handleSessionExpired = () => {
      setAuthState("signed-out");
      setUsername("");
      setPassword("");
      setConfirmPassword("");
      setError("Your session expired. Please sign in again.");
    };
    window.addEventListener("pm:session-expired", handleSessionExpired);

    fetch("/api/auth/session", { credentials: "same-origin" })
      .then((response) => {
        if (!isMounted) return;
        if (response.status === 401) {
          setAuthState("signed-out");
          return;
        }
        if (!response.ok) {
          throw new Error("Session check failed");
        }
        setAuthState("signed-in");
      })
      .catch(() => {
        if (!isMounted) return;
        setError("Unable to check your sign-in. Please try again.");
        setAuthState("signed-out");
      });

    return () => {
      isMounted = false;
      window.removeEventListener("pm:session-expired", handleSessionExpired);
    };
  }, []);

  const handleAuth = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError("");
    setIsSubmitting(true);

    try {
      const endpoint = authMode === "sign-up" ? "/api/auth/signup" : "/api/auth/login";
      const response = await fetch(endpoint, {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(
          authMode === "sign-up"
            ? { username, password, confirm_password: confirmPassword }
            : { username, password }
        ),
      });
      if (response.status === 409) {
        setError("That username is already registered.");
        return;
      }
      if (response.status === 422) {
        setError("Use a 3-character username and matching passwords with at least 8 characters.");
        return;
      }
      if (response.status === 401) {
        setError("Incorrect username or password.");
        return;
      }
      if (!response.ok) {
        setError("Sign-in failed. Please try again.");
        return;
      }
      setAuthState("signed-in");
    } catch {
      setError("Unable to reach the sign-in service. Please try again.");
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleLogout = async () => {
    setError("");
    try {
      const response = await fetch("/api/auth/logout", {
        method: "POST",
        credentials: "same-origin",
      });
      if (!response.ok) {
        setError("Sign-out failed. Please try again.");
        return;
      }
      setAuthState("signed-out");
      setUsername("");
      setPassword("");
      setConfirmPassword("");
    } catch {
      setError("Unable to reach the sign-in service. Please try again.");
    }
  };

  if (authState === "checking") {
    return (
      <main className="flex min-h-screen items-center justify-center px-6">
        <p role="status" className="text-sm font-semibold text-[var(--gray-text)]">
          Checking sign-in...
        </p>
      </main>
    );
  }

  if (authState === "signed-in") {
    return (
      <>
        <div className="mx-auto flex max-w-[1500px] justify-end px-6 pt-4">
          <button
            type="button"
            onClick={handleLogout}
            className="rounded-full border border-[var(--stroke)] bg-white px-4 py-2 text-xs font-semibold uppercase tracking-wide text-[var(--navy-dark)] transition hover:border-[var(--primary-blue)]"
          >
            Sign out
          </button>
        </div>
        {error && <p role="alert" className="px-6 text-right text-sm text-red-700">{error}</p>}
        <KanbanBoard />
      </>
    );
  }

  return (
    <main className="flex min-h-screen items-center justify-center px-6 py-12">
      <section className="w-full max-w-md rounded-[32px] border border-[var(--stroke)] bg-white p-8 shadow-[var(--shadow)]">
        <div className="mb-7 h-1.5 w-16 rounded-full bg-[var(--accent-yellow)]" />
        <p className="text-xs font-semibold uppercase tracking-[0.3em] text-[var(--gray-text)]">
          Project Management
        </p>
        <h1 className="mt-3 font-display text-3xl font-semibold text-[var(--navy-dark)]">
          {authMode === "sign-up" ? "Create your FlowDeck account" : "Sign in to FlowDeck"}
        </h1>
        <form className="mt-8 space-y-5" onSubmit={handleAuth}>
          <label className="block space-y-2 text-sm font-semibold text-[var(--navy-dark)]">
            Username
            <input
              autoComplete="username"
              className="w-full rounded-xl border border-[var(--stroke)] px-4 py-3 font-normal outline-none focus:border-[var(--primary-blue)]"
              name="username"
              onChange={(event) => setUsername(event.target.value)}
              required
              value={username}
            />
          </label>
          <label className="block space-y-2 text-sm font-semibold text-[var(--navy-dark)]">
            Password
            <input
              autoComplete="current-password"
              className="w-full rounded-xl border border-[var(--stroke)] px-4 py-3 font-normal outline-none focus:border-[var(--primary-blue)]"
              name="password"
              onChange={(event) => setPassword(event.target.value)}
              required
              type="password"
              value={password}
            />
          </label>
          {authMode === "sign-up" && (
            <label className="block space-y-2 text-sm font-semibold text-[var(--navy-dark)]">
              Confirm password
              <input
                autoComplete="new-password"
                className="w-full rounded-xl border border-[var(--stroke)] px-4 py-3 font-normal outline-none focus:border-[var(--primary-blue)]"
                name="confirm_password"
                onChange={(event) => setConfirmPassword(event.target.value)}
                required
                type="password"
                value={confirmPassword}
              />
            </label>
          )}
          {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
          <button
            className="w-full rounded-full bg-[var(--secondary-purple)] px-5 py-3 text-sm font-semibold text-white transition hover:opacity-90 disabled:cursor-wait disabled:opacity-60"
            disabled={isSubmitting}
            type="submit"
          >
            {isSubmitting
              ? authMode === "sign-up"
                ? "Creating account..."
                : "Signing in..."
              : authMode === "sign-up"
                ? "Create account"
                : "Sign in"}
          </button>
        </form>
        <button
          type="button"
          className="mt-5 w-full text-sm font-semibold text-[var(--primary-blue)]"
          onClick={() => {
            setAuthMode(authMode === "sign-in" ? "sign-up" : "sign-in");
            setError("");
            setConfirmPassword("");
          }}
        >
          {authMode === "sign-in"
            ? "New to FlowDeck? Create an account"
            : "Already have an account? Sign in"}
        </button>
      </section>
    </main>
  );
};
