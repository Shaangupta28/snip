import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { shortDate } from "../format";
import type { DayCount } from "../types";

const INK = "#0f1b2d";
const MUTED = "#566074";
const SIGNAL = "#1d4ed8";
const RULE = "#d6dae2";

export default function ClicksChart({ data }: { data: DayCount[] }) {
  return (
    <div role="img" aria-label="Clicks per day" className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data} margin={{ top: 8, right: 8, bottom: 0, left: -18 }}>
          <defs>
            <linearGradient id="fill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor={SIGNAL} stopOpacity={0.22} />
              <stop offset="100%" stopColor={SIGNAL} stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid vertical={false} stroke={RULE} strokeDasharray="3 4" />
          <XAxis
            dataKey="date" tickFormatter={shortDate} tick={{ fill: MUTED, fontSize: 12 }}
            tickLine={false} axisLine={{ stroke: RULE }} minTickGap={36}
          />
          <YAxis allowDecimals={false} tick={{ fill: MUTED, fontSize: 12 }} tickLine={false} axisLine={false} />
          <Tooltip
            cursor={{ stroke: INK, strokeWidth: 1 }}
            contentStyle={{ border: `1px solid ${RULE}`, borderRadius: 6, boxShadow: "none", fontSize: 13 }}
            labelFormatter={(d) => shortDate(String(d))}
            formatter={(v) => [v, "Clicks"]}
          />
          <Area type="monotone" dataKey="clicks" stroke={SIGNAL} strokeWidth={2} fill="url(#fill)" dot={false} isAnimationActive={false}
                activeDot={{ r: 4, fill: SIGNAL, stroke: "#fff", strokeWidth: 2 }} />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
