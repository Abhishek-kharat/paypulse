import AlertsPanel from "./components/AlertsPanel.jsx";
import LiveFeed from "./components/LiveFeed.jsx";
import StatStrip from "./components/StatStrip.jsx";
import TrafficChart from "./components/TrafficChart.jsx";
import { useLiveFeed } from "./useLiveFeed.js";

export default function App() {
  const { transactions, alerts, stats, connected, loaded } = useLiveFeed();

  return (
    <>
      <header className="topbar">
        <h1>PayPulse</h1>
        <p className={`live ${connected ? "on" : "off"}`} role="status">
          <span className="dot" aria-hidden="true" />
          {connected ? "Live" : "Reconnecting"}
        </p>
        <a href="http://localhost:8000/checkout/" target="_blank" rel="noreferrer">
          Open test checkout
        </a>
      </header>

      <main className="layout">
        <StatStrip stats={stats} />
        <div className="left">
          <TrafficChart data={stats?.per_minute} />
          <LiveFeed transactions={transactions} loaded={loaded} />
        </div>
        <AlertsPanel alerts={alerts} loaded={loaded} />
      </main>
    </>
  );
}
