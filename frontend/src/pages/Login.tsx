import { useState, type FormEvent } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { useAuth } from "../auth";
import { passkeyCeremony, passkeysSupported } from "../passkey";

export default function Login() {
  const { username: loggedIn, loading, setUsername } = useAuth();
  const navigate = useNavigate();
  const [name, setName] = useState("");
  const [busy, setBusy] = useState<"login" | "register" | null>(null);
  const [error, setError] = useState("");
  const supported = passkeysSupported();
  const host = window.location.host;

  if (!loading && loggedIn) return <Navigate to="/dashboard" replace />;

  async function run(kind: "login" | "register", e?: FormEvent) {
    e?.preventDefault();
    setError("");
    if (!/^[a-zA-Z0-9_.-]{3,30}$/.test(name)) {
      setError("Use 3-30 letters, numbers, dots, dashes or underscores for your username");
      return;
    }
    setBusy(kind);
    try {
      setUsername(await passkeyCeremony(kind, name));
      navigate("/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong. Try again");
    } finally {
      setBusy(null);
    }
  }

  return (
    <div className="mx-auto grid min-h-screen max-w-6xl items-center gap-14 px-6 py-12 lg:grid-cols-[1.15fr_1fr]">
      <section aria-hidden="true" className="min-w-0 select-none">
        <p className="break-all font-mono text-[0.95rem] leading-relaxed text-muted">
          https://www.northfield-outfitters.com/collections/summer-2026/products/linen-camp-shirt?variant=44182031&amp;utm_source=newsletter&amp;utm_medium=email&amp;utm_campaign=june-launch
        </p>
        <div className="my-5 flex items-center gap-3 text-ink">
          <span className="text-2xl leading-none">✂</span>
          <span className="h-0 flex-1 border-t-2 border-dashed border-ink" />
        </div>
        <p className="break-all font-mono text-2xl sm:text-4xl">
          <span className="text-muted">{host}/</span><span className="marker">k7Xa29Q</span>
        </p>
      </section>

      <section className="min-w-0">
        <h1 className="text-4xl font-extrabold leading-tight tracking-tight">
          Short links you can actually track
        </h1>
        <p className="mt-3 max-w-md text-lg text-muted">
          Make a short link, share it anywhere and see who clicks. Sign in with your fingerprint, face or device PIN.
          There is no password.
        </p>

        <form onSubmit={(e) => run("login", e)} className="mt-8 max-w-md" noValidate>
          <label htmlFor="username" className="mb-1.5 block font-medium">Username</label>
          <input
            id="username" value={name} onChange={(e) => setName(e.target.value.trim())}
            autoComplete="username webauthn" autoFocus spellCheck={false}
            className="w-full rounded border border-ink/40 bg-white px-3.5 py-2.5 text-lg focus:border-ink"
          />
          <div className="mt-4 flex flex-wrap gap-3">
            <button type="submit" disabled={busy !== null || !supported}
                    className="rounded bg-ink px-6 py-2.5 font-semibold text-paper hover:opacity-90 disabled:opacity-50">
              {busy === "login" ? "Waiting for your device…" : "Log in"}
            </button>
            <button type="button" onClick={() => run("register")} disabled={busy !== null || !supported}
                    className="rounded border border-ink px-6 py-2.5 font-semibold hover:bg-ink hover:text-paper disabled:opacity-50">
              {busy === "register" ? "Waiting for your device…" : "Create account"}
            </button>
          </div>
          <p role="alert" className="mt-4 min-h-6 font-medium text-danger">{error}</p>
          {!supported && (
            <p className="mt-2 text-danger">
              This browser doesn't support passkeys. Use a recent version of Chrome, Edge, Safari or Firefox.
            </p>
          )}
        </form>
      </section>
    </div>
  );
}
