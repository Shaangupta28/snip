import { number } from "../format";
import type { NameCount } from "../types";

/** A ranked list with a thin bar behind each row. Used for referrers and devices. */
export default function Breakdown({ title, items, capitalize = false }: { title: string; items: NameCount[]; capitalize?: boolean }) {
  const max = Math.max(1, ...items.map((i) => i.clicks));
  return (
    <section>
      <h3 className="mb-3 text-lg font-semibold">{title}</h3>
      {items.length === 0 ? (
        <p className="text-muted">No clicks in this period.</p>
      ) : (
        <ul className="divide-y divide-rule border-y border-rule">
          {items.map((item) => (
            <li key={item.name} className="relative flex items-center justify-between py-2.5">
              <span aria-hidden className="absolute inset-y-1.5 left-0 rounded-sm bg-signal/10"
                    style={{ width: `${(item.clicks / max) * 100}%` }} />
              <span className={`relative pl-2 ${capitalize ? "first-letter:uppercase" : ""}`}>{item.name}</span>
              <span className="relative pr-2 font-mono text-sm tabular-nums">{number(item.clicks)}</span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
