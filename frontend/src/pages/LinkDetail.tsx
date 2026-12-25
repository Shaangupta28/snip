import { useEffect, useState, type FormEvent } from "react";
import { Link as RouterLink, useNavigate, useParams } from "react-router-dom";
import { api } from "../api";
import Breakdown from "../components/Breakdown";
import ClicksChart from "../components/ClicksChart";
import CopyButton from "../components/CopyButton";
import { longDate, number, withoutProtocol } from "../format";
import type { Link, Stats } from "../types";

const RANGES = [7, 30, 90];

export default function LinkDetail() {
  const id = Number(useParams().id);
  const navigate = useNavigate();
  const [link, setLink] = useState<Link | null>(null);
  const [stats, setStats] = useState<Stats | null>(null);
  const [days, setDays] = useState(30);
  const [error, setError] = useState("");
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState("");
  const [confirmDelete, setConfirmDelete] = useState(false);

  useEffect(() => {
    api.link(id).then(setLink).catch((e) => setError(e instanceof Error ? e.message : "Could not load this link"));
  }, [id]);

  useEffect(() => {
    api.stats(id, days).then(setStats).catch(() => {});
  }, [id, days]);

  async function saveDestination(e: FormEvent) {
    e.preventDefault();
    setError("");
    try {
      setLink(await api.updateLink(id, draft));
      setEditing(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save the new destination");
    }
  }

  async function remove() {
    if (!confirmDelete) { setConfirmDelete(true); return; }
    await api.deleteLink(id);
    navigate("/dashboard");
  }

  if (error && !link) {
    return (
      <div>
        <p role="alert" className="text-lg text-danger">{error}</p>
        <RouterLink to="/dashboard" className="mt-3 inline-block font-medium underline">Back to your links</RouterLink>
      </div>
    );
  }
  if (!link) return <p className="text-muted">Loading…</p>;

  return (
    <div className="space-y-10">
      <div>
        <RouterLink to="/dashboard" className="text-muted hover:text-ink">‹ Your links</RouterLink>
        <div className="mt-4 flex flex-wrap items-center gap-4">
          <h1 className="marker text-3xl font-medium sm:text-4xl">{withoutProtocol(link.short_url)}</h1>
          <CopyButton text={link.short_url} label="Copy link" />
        </div>

        {editing ? (
          <form onSubmit={saveDestination} className="mt-4 flex flex-col gap-3 sm:flex-row">
            <label htmlFor="dest" className="sr-only">New destination</label>
            <input id="dest" value={draft} onChange={(e) => setDraft(e.target.value)} autoFocus required spellCheck={false}
                   className="min-w-0 flex-1 rounded border border-ink/40 bg-white px-3 py-2" />
            <button className="rounded bg-ink px-5 py-2 font-semibold text-paper">Save destination</button>
            <button type="button" onClick={() => { setEditing(false); setError(""); }}
                    className="rounded border border-rule px-5 py-2 font-medium">Cancel</button>
          </form>
        ) : (
          <p className="mt-3 flex flex-wrap items-baseline gap-x-3">
            <span className="text-muted">Goes to</span>
            <a href={link.target_url} target="_blank" rel="noreferrer noopener"
               className="break-all font-mono text-[0.95rem] underline decoration-rule underline-offset-4 hover:decoration-ink">
              {link.target_url}
            </a>
            <button onClick={() => { setDraft(link.target_url); setEditing(true); }}
                    className="font-medium text-signal underline underline-offset-4">Change destination</button>
          </p>
        )}
        <p role="alert" className="mt-2 min-h-6 font-medium text-danger">{error}</p>
        <p className="text-sm text-muted">
          Created {longDate(link.created_at)}
          {link.expires_at && <> · expires {longDate(link.expires_at)}</>}
        </p>
      </div>

      <section aria-labelledby="clicks-title">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h2 id="clicks-title" className="sr-only">Clicks</h2>
            <p className="text-6xl font-extrabold tabular-nums tracking-tight">{number(stats?.total_clicks ?? link.clicks)}</p>
            <p className="text-muted">
              {stats ? `${number(stats.period_clicks)} in the last ${days} days` : "clicks in total"}
            </p>
          </div>
          <div role="group" aria-label="Time range" className="flex overflow-hidden rounded border border-rule">
            {RANGES.map((r) => (
              <button key={r} onClick={() => setDays(r)} aria-pressed={days === r}
                      className={`px-4 py-1.5 text-sm font-medium ${days === r ? "bg-ink text-paper" : "bg-white hover:bg-paper"}`}>
                {r} days
              </button>
            ))}
          </div>
        </div>
        <div className="mt-6">{stats ? <ClicksChart data={stats.daily} /> : <p className="text-muted">Loading chart…</p>}</div>
      </section>

      {stats && (
        <div className="grid gap-10 md:grid-cols-2">
          <Breakdown title="Where clicks came from" items={stats.referrers} />
          <Breakdown title="Devices" items={stats.devices} capitalize />
        </div>
      )}

      <section className="border-t border-rule pt-6">
        <button onClick={remove} onBlur={() => setConfirmDelete(false)}
                className={`rounded border px-4 py-2 font-medium ${confirmDelete ? "border-danger bg-danger text-white" : "border-rule text-danger hover:border-danger"}`}>
          {confirmDelete ? "Click again to delete for good" : "Delete this link"}
        </button>
        <p className="mt-2 text-sm text-muted">Deleting removes the short link and all of its click history.</p>
      </section>
    </div>
  );
}
