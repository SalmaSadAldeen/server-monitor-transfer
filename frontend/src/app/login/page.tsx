import { LoginForm } from "@/components/auth/LoginForm";
import { Logo } from "@/components/ui/Logo";
import { ThemeToggle } from "@/components/ui/ThemeToggle";

export default function LoginPage() {
  return (
    <main className="login">
      <div className="login-side">
        <div className="brand">
          <Logo />
          <span>Server Monitor</span>
        </div>
        <h1>Your server, at a glance.</h1>
        <p className="note">Move files and watch how the machine is coping.</p>
        <LoginForm />
        <ThemeToggle />
      </div>
      <svg className="login-art" viewBox="0 0 600 600" preserveAspectRatio="none" aria-hidden="true">
        {Array.from({ length: 42 }, (_, i) => {
          // Fixed shape (no randomness) so the static export stays stable
          const up = 40 + Math.abs(Math.sin(i * 0.55) * Math.cos(i * 0.21)) * 220;
          const down = 25 + Math.abs(Math.cos(i * 0.37)) * 150;
          const x = 8 + i * 14;
          return (
            <g key={i}>
              <rect x={x} y={296 - up} width="6" height={up} rx="3" fill="var(--incoming)" />
              <rect x={x} y="304" width="6" height={down} rx="3" fill="var(--outgoing)" />
            </g>
          );
        })}
      </svg>
    </main>
  );
}
