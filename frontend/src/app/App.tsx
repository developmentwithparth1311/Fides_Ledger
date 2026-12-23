import { useEffect, useState } from "react";
import { fetchHealth, type HealthResponse } from "../api/client";

type HealthState =
  | { kind: "loading" }
  | { kind: "ok"; data: HealthResponse }
  | { kind: "error"; message: string };

export function App() {
  const [health, setHealth] = useState<HealthState>({ kind: "loading" });

  useEffect(() => {
    const controller = new AbortController();
    fetchHealth(controller.signal)
      .then((data) => setHealth({ kind: "ok", data }))
      .catch((err: unknown) => {
        if (controller.signal.aborted) return;
        const message = err instanceof Error ? err.message : "Backend unavailable";
        setHealth({ kind: "error", message });
      });
    return () => controller.abort();
  }, []);

  return (
    <div>
      <div className="synthetic-banner" role="status">
        Synthetic data prototype — Simulated consent &amp; offline demo (TechFiesta &rsquo;27 FT-06).
        Not a lender score, approval engine, or live AA/GSTN integration.
      </div>
      <main className="app-shell">
        <header>
          <h1>VyaparSetu</h1>
          <p>
            Owner-facing financial health and cash-decision copilot showing what the records
            support, how complete that evidence is, and which near-term actions hold across
            plausible interpretations.
          </p>
        </header>

        <section className="card" aria-labelledby="system-status-heading">
          <h2 id="system-status-heading">Local Prototype Status</h2>
          {health.kind === "loading" && (
            <p>
              <span className="status-badge status-pending">Checking backend…</span>
            </p>
          )}
          {health.kind === "ok" && (
            <div>
              <p>
                <span className="status-badge status-ok">Backend Connected</span>
              </p>
              <dl>
                <dt>Service</dt>
                <dd>{health.data.service}</dd>
                <dt>Version</dt>
                <dd>{health.data.version}</dd>
                <dt>SQLite</dt>
                <dd>{health.data.sqlite_version}</dd>
                <dt>Request ID</dt>
                <dd>
                  <code>{health.data.request_id}</code>
                </dd>
              </dl>
            </div>
          )}
          {health.kind === "error" && (
            <div>
              <p>
                <span className="status-badge status-offline">Backend Offline</span>
              </p>
              <p>{health.message}</p>
            </div>
          )}
        </section>
      </main>
    </div>
  );
}
