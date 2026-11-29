import { useEffect, useState, type ReactNode } from "react";
import { redirectToLogin } from "./api/client";

/**
 * Asks the server whether a login is needed before the dashboard renders. Nothing is shown while
 * waiting or while the browser is being sent to /login. If the status call itself fails, the app
 * renders as usual (its own calls report the problem; a missing session is caught by the 401
 * handler).
 */
export function AuthGate({ children }: { children: ReactNode }) {
  const [ready, setReady] = useState(false);

  useEffect(() => {
    let cancelled = false;
    fetch("/api/auth/status")
      .then((response) => (response.ok ? response.json() : null))
      .then((status: { enabled?: boolean; authenticated?: boolean } | null) => {
        if (cancelled) return;
        if (status?.enabled && !status.authenticated) {
          redirectToLogin();
          return;
        }
        setReady(true);
      })
      .catch(() => {
        if (!cancelled) setReady(true);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return ready ? <>{children}</> : null;
}
