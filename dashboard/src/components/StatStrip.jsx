import { inrCompact } from "../format.js";

export default function StatStrip({ stats }) {
  const dash = "-";
  const items = [
    { label: "Payments", value: stats ? stats.total.toLocaleString("en-IN") : dash },
    { label: "Volume", value: stats ? inrCompact(stats.volume) : dash },
    { label: "Approval rate", value: stats ? `${stats.approval_rate}%` : dash },
    { label: "Flagged", value: stats ? stats.flagged : dash, tone: "flagged" },
    { label: "Declined", value: stats ? stats.declined : dash, tone: "declined" },
    { label: "Alerts raised", value: stats ? stats.alerts : dash },
  ];

  return (
    <dl className="strip">
      {items.map((item) => (
        <div key={item.label}>
          <dt>{item.label}</dt>
          <dd className={item.tone}>{item.value}</dd>
        </div>
      ))}
    </dl>
  );
}
