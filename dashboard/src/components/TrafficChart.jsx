import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { hhmm } from "../format.js";

const INK = "#1b2a41";
const DECLINED = "#b83247";
const MUTED = "#5f6f84";

export default function TrafficChart({ data }) {
  const rows = (data || []).map((d) => ({ ...d, label: hhmm(d.minute) }));

  return (
    <section className="panel">
      <h2>Payments per minute</h2>
      <p className="sub">Last 30 minutes. The red line counts flagged and declined payments.</p>
      <div className="chart-box">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={rows} margin={{ top: 8, right: 8, left: -18, bottom: 0 }}>
            <CartesianGrid stroke="#d6dee7" vertical={false} />
            <XAxis dataKey="label" tickLine={false} axisLine={false} interval={4} stroke={MUTED} fontSize={12} />
            <YAxis allowDecimals={false} tickLine={false} axisLine={false} stroke={MUTED} fontSize={12} />
            <Tooltip />
            <Line type="monotone" dataKey="count" name="All payments" stroke={INK} strokeWidth={2} dot={false} isAnimationActive={false} />
            <Line type="monotone" dataKey="flagged" name="Flagged or declined" stroke={DECLINED} strokeWidth={2} dot={false} isAnimationActive={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </section>
  );
}
