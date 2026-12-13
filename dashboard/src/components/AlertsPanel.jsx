import { RULE_LABELS, clock, inr } from "../format.js";

export default function AlertsPanel({ alerts, loaded }) {
  return (
    <aside className="panel alerts">
      <h2>Fraud alerts</h2>
      {loaded && alerts.length === 0 ? (
        <p className="empty">No alerts yet. Alerts appear here when a payment breaks a fraud rule.</p>
      ) : (
        <ul>
          {alerts.map((a) => (
            <li key={a.id} className={a.severity}>
              <div className="alert-head">
                <strong>{RULE_LABELS[a.rule_code] || a.rule_code}</strong>
                <time>{clock(a.created_at)}</time>
              </div>
              <p>{a.message}</p>
              <small>{a.merchant}, {inr(a.amount)}, {a.txn_ref}</small>
            </li>
          ))}
        </ul>
      )}
    </aside>
  );
}
