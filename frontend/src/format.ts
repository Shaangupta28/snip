export const number = (n: number) => n.toLocaleString("en-US");

export function hostOf(url: string): string {
  try {
    return new URL(url).host.replace(/^www\./, "");
  } catch {
    return url;
  }
}

/** Dates arrive as UTC without a timezone suffix, so add the "Z" before parsing. */
const asUtc = (iso: string) => new Date(iso.endsWith("Z") ? iso : iso + "Z");

export function timeAgo(iso: string): string {
  const seconds = Math.max(0, (Date.now() - asUtc(iso).getTime()) / 1000);
  if (seconds < 60) return "just now";
  const units: [number, string][] = [[86400, "day"], [3600, "hour"], [60, "minute"]];
  for (const [size, name] of units) {
    if (seconds >= size) {
      const n = Math.floor(seconds / size);
      return `${n} ${name}${n === 1 ? "" : "s"} ago`;
    }
  }
  return "just now";
}

export function shortDate(isoDay: string): string {
  return new Date(isoDay + "T00:00:00Z").toLocaleDateString("en-US", {
    month: "short", day: "numeric", timeZone: "UTC",
  });
}

export function longDate(iso: string): string {
  return asUtc(iso).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" });
}

/** "snip.link/aB3xK9q" without the protocol, for display. */
export const withoutProtocol = (url: string) => url.replace(/^https?:\/\//, "");
