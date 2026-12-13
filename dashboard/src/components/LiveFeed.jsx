import { clock, inr } from "../format.js";

export default function LiveFeed({ transactions, loaded }) {
  return (
    <section className="panel">
      <h2>Live payments</h2>
      {loaded && transactions.length === 0 ? (
        <p className="empty">
          No payments yet. Open the test checkout, or run <code>python simulate.py</code> to send some.
        </p>
      ) : (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Time</th>
                <th>Reference</th>
                <th>Merchant</th>
                <th>Card</th>
                <th>Country</th>
                <th className="num">Amount</th>
                <th className="num">Risk</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {transactions.map((t) => (
                <tr key={t.id} className={t.fresh ? "fresh" : undefined}>
                  <td>{clock(t.created_at)}</td>
                  <td className="ref">{t.txn_ref}</td>
                  <td>{t.merchant}</td>
                  <td>{t.card_brand} •••• {t.card_last4}</td>
                  <td>{t.country}</td>
                  <td className="num">{inr(t.amount)}</td>
                  <td className="num">{t.risk_score}</td>
                  <td><span className={`chip ${t.status}`}>{t.status}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
