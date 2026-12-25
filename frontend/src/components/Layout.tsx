import type { ReactNode } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../auth";

export default function Layout({ children }: { children: ReactNode }) {
  const { username, logout } = useAuth();
  const navigate = useNavigate();

  return (
    <div className="mx-auto min-h-screen max-w-5xl px-5 sm:px-8">
      <header className="flex items-center justify-between border-b border-rule py-5">
        <Link to="/dashboard" className="text-2xl font-extrabold tracking-tight">
          sn<span className="marker !px-[0.1em]">i</span>p
        </Link>
        <div className="flex items-center gap-4 text-sm">
          <span className="text-muted">Signed in as <strong className="font-semibold text-ink">{username}</strong></span>
          <button
            onClick={async () => { await logout(); navigate("/login"); }}
            className="rounded border border-rule px-3 py-1.5 font-medium hover:border-ink"
          >
            Log out
          </button>
        </div>
      </header>
      <main className="py-10">{children}</main>
    </div>
  );
}
