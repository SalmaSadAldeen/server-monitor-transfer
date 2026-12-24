import { formatUptime } from "@/lib/format";
import { Logo } from "./Logo";
import { ThemeToggle } from "./ThemeToggle";

interface Props {
  uptime: number | null;
  error: string | null;
  onLogout: () => void;
}

export function Header({ uptime, error, onLogout }: Props) {
  return (
    <header className="header">
      <div className="brand">
        <Logo />
        <span>Server Monitor</span>
      </div>
      <p className={error ? "status down" : "status"} role="status">
        {error ?? (uptime == null ? "Connected" : `Online for ${formatUptime(uptime)}`)}
      </p>
      <ThemeToggle />
      <button className="button quiet" onClick={onLogout}>
        Sign out
      </button>
    </header>
  );
}
