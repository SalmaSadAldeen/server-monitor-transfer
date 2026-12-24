"use client";

import { FilesSection } from "@/components/files/FilesSection";
import { MonitoringSection } from "@/components/monitoring/MonitoringSection";
import { Header } from "@/components/ui/Header";
import { useAuth } from "@/hooks/useAuth";
import { useMetrics } from "@/hooks/useMetrics";

function Dashboard({ logout, onExpired }: { logout: () => void; onExpired: () => void }) {
  const { samples, latest, error } = useMetrics(onExpired);

  return (
    <div className="shell">
      <Header uptime={latest?.uptime_seconds ?? null} error={error} onLogout={logout} />
      <main>
        <MonitoringSection samples={samples} />
        <FilesSection onExpired={onExpired} />
      </main>
    </div>
  );
}

export default function Home() {
  const { status, retry, logout, onExpired } = useAuth();

  if (status === "ready") return <Dashboard logout={logout} onExpired={onExpired} />;

  return (
    <main className="center">
      {status === "checking" ? (
        <p>Connecting to the server</p>
      ) : (
        <>
          <p>Can&apos;t reach the server. Check that the backend is running.</p>
          <button className="button primary" onClick={retry}>
            Try again
          </button>
        </>
      )}
    </main>
  );
}
