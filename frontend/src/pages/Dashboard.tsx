import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Link as RouterLink } from "react-router-dom";
import { api } from "../api";
import CopyButton from "../components/CopyButton";
import { hostOf, number, timeAgo, withoutProtocol } from "../format";
import type { Link, Summary } from "../types";

function CreateForm({ onCreated }: { onCreated: (link: Link) => void }) {
  const [url, setUrl] = useState("");
  const [alias, setAlias] = useState("");
  const [days, setDays] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [created, setCreated] = useState<Link | null>(null);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      const link = await api.createLink({
        url,
        alias: alias || undefined,
        expires_in_days: days ? Number(days) : undefined,
      });
      setCreated(link);
      setUrl(""); setAlias(""); setDays("");
      onCreated(link);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong. Try again");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section aria-labelledby="create-title">
      <h1 id="create-title" className="text-3xl font-extrabold tracking-tight">Shorten a link</h1>
      <form onSubmit={submit} className="mt-4">
        <div className="flex flex-col gap-3 sm:flex-row">
          <label htmlFor="url" className="sr-only">Long link</label>
          <input
            id="url" value={url} onChange={(e) => setUrl(e.target.value)} required spellCheck={false}
            placeholder="Paste a long link here"
            className="min-w-0 flex-1 rounded border border-ink/40 bg-white px-4 py-3 text-lg focus:border-ink"
          />
          <button disabled={busy}
                  className="rounded bg-ink px-7 py-3 text-lg font-semibold text-paper hover:opacity-90 disabled:opacity-50">
            {busy ? "Shortening…" : "Shorten link"}
          </button>
        </div>
        <details className="mt-3 text-sm">
          <summary className="w-fit cursor-pointer font-medium text-muted hover:text-ink">Custom name and expiry</summary>
          <div className="mt-3 grid gap-3 sm:grid-cols-2">
            <div>
              <label htmlFor="alias" className="mb-1 block font-medium">Custom name (optional)</label>
              <input id="alias" value={alias} onChange={(e) => setAlias(e.target.value.trim())} spellCheck={false}
                     placeholder="my-portfolio" className="w-full rounded border border-ink/40 bg-white px-3 py-2 font-mono" />
            </div>
            <div>
              <label htmlFor="days" className="mb-1 block font-medium">Expires after</label>
              <select id="days" value={days} onChange={(e) => setDays(e.target.value)}
                      className="w-full rounded border border-ink/40 bg-white px-3 py-2">
                <option value="">Never</option>
                <option value="1">1 day</option>
                <option value="7">7 days</option>
                <option value="30">30 days</option>
                <option value="365">1 year</option>
              </select>
            </div>
          </div>
        </details>
        <p role="alert" className="mt-3 min-h-6 font-medium text-danger">{error}</p>
      </form>

      {created && (
        <div className="mt-2 border-t-2 border-dashed border-ink pt-5">
          <p className="text-muted">Your short link is ready</p>
          <div className="mt-2 flex flex-wrap items-center gap-4">
            <span className="marker text-2xl sm:text-3xl">{withoutProtocol(created.short_url)}</span>
            <CopyButton text={created.short_url} label="Copy link" />
          </div>
        </div>
      )}
    </section>
  );
}

function Stat({ value, label }: { value: number; label: string }) {
  return (
    <div className="px-5 first:pl-0 sm:px-8">
      <dd className="text-4xl font-extrabold tabular-nums tracking-tight">{number(value)}</dd>
      <dt className="text-muted">{label}</dt>
    </div>
  );
}

export default function Dashboard() {
  const [summary, setSummary] = useState<Summary | null>(null);
  const [links, setLinks] = useState<Link[] | null>(null);
  const [query, setQuery] = useState("");
  const [error, setError] = useState("");

  const loadSummary = useCallback(() => api.summary().then(setSummary).catch(() => {}), []);
  useEffect(() => { loadSummary(); }, [loadSummary]);

  // Wait 250 ms after the last keystroke before searching, so we don't send a request per letter.
  useEffect(() => {
    const timer = setTimeout(() => {
      api.links(query).then((r) => { setLinks(r.items); setError(""); })
        .catch((e) => setError(e instanceof Error ? e.message : "Could not load your links"));
    }, query ? 250 : 0);
    return () => clearTimeout(timer);
  }, [query]);

  function handleCreated(link: Link) {
    if (!query) setLinks((prev) => [link, ...(prev ?? [])]);
    loadSummary();
  }

  return (
    <div className="space-y-12">
      <CreateForm onCreated={handleCreated} />

      {summary && (
        <dl className="flex divide-x divide-rule border-y border-rule py-5">
          <Stat value={summary.links} label={summary.links === 1 ? "link" : "links"} />
          <Stat value={summary.clicks_total} label="clicks in total" />
          <Stat value={summary.clicks_7d} label="clicks in the last 7 days" />
        </dl>
      )}

      <section aria-labelledby="links-title">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <h2 id="links-title" className="text-2xl font-bold">Your links</h2>
          <div>
            <label htmlFor="search" className="sr-only">Search your links</label>
            <input id="search" type="search" value={query} onChange={(e) => setQuery(e.target.value)}
                   placeholder="Search links" className="w-60 rounded border border-rule bg-white px-3 py-1.5" />
          </div>
        </div>

        {error && <p role="alert" className="text-danger">{error}</p>}
        {links === null && !error && <p className="text-muted">Loading your links…</p>}
        {links?.length === 0 && (
          <p className="border-y border-rule py-8 text-lg text-muted">
            {query ? "No links match that search." : "You have no links yet. Paste a long link above to make your first short one."}
          </p>
        )}

        {links && links.length > 0 && (
          <ul className="divide-y divide-rule border-y border-rule">
            {links.map((link) => (
              <li key={link.id} className="relative grid grid-cols-[1fr_auto] items-center gap-x-4 gap-y-1 py-4 hover:bg-white sm:grid-cols-[minmax(0,1.1fr)_minmax(0,1.4fr)_6.5rem_7rem] sm:px-2">
                <div className="flex items-center gap-3">
                  <RouterLink to={`/dashboard/links/${link.id}`}
                              className="marker text-lg after:absolute after:inset-0" aria-label={`Open stats for ${link.code}`}>
                    /{link.code}
                  </RouterLink>
                  <CopyButton text={link.short_url} />
                </div>
                <p className="col-span-2 row-start-2 truncate text-muted sm:col-span-1 sm:row-start-auto" title={link.target_url}>
                  {hostOf(link.target_url)}
                  <span className="text-muted/70">{new URL(link.target_url).pathname.replace(/^\/$/, "")}</span>
                </p>
                <p className="text-right tabular-nums sm:text-left">
                  <strong className="text-lg font-semibold">{number(link.clicks)}</strong>
                  <span className="text-muted"> {link.clicks === 1 ? "click" : "clicks"}</span>
                </p>
                <p className="hidden text-right text-sm text-muted sm:block">{timeAgo(link.created_at)}</p>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
