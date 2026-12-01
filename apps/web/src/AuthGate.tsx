import { useEffect, useState, type ReactNode } from "react";
import { redirectToLogin } from "./api/client";

/**
 * Asks the server whether a login is needed before the dashboard renders. Nothing is shown while
 * waiting or while the browser is being sent to /login. If the status call itself fails, the service
 * is down or not configured (on Vercel the API refuses to start without a password), so the page says
 * so instead of showing a workspace in which nothing can be calculated.
 */
export function AuthGate({ children }: { children: ReactNode }) {
  const [ready, setReady] = useState(false);
  const [unavailable, setUnavailable] = useState(false);

  useEffect(() => {
    let cancelled = false;
    fetch("/api/auth/status")
      .then((response) => (response.ok ? response.json() : null))
      .then((status: { enabled?: boolean; authenticated?: boolean } | null) => {
        if (cancelled) return;
        if (status === null) {
          setUnavailable(true);
          return;
        }
        if (status.enabled && !status.authenticated) {
          redirectToLogin();
          return;
        }
        setReady(true);
      })
      .catch(() => {
        if (!cancelled) setUnavailable(true);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  if (unavailable) {
    return (
      <main className="page" role="alert">
        <h1>The calculation service is not available</h1>
        <p>The server did not answer. If you run the site yourself, check that the API is running and, on a host, that STAINLESS_CSM_PASSWORD is set.</p>
      </main>
    );
  }
  return ready ? <>{children}</> : null;
}
