import { useCallback, useEffect, useRef, useState } from "react";

const FEED_SIZE = 25;
const ALERT_SIZE = 20;

/** Loads existing data once, then keeps it live through a WebSocket. */
export function useLiveFeed() {
  const [transactions, setTransactions] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [stats, setStats] = useState(null);
  const [connected, setConnected] = useState(false);
  const [loaded, setLoaded] = useState(false);
  const statsTimer = useRef(null);

  const loadStats = useCallback(async () => {
    try {
      const res = await fetch("/api/stats");
      if (res.ok) setStats(await res.json());
    } catch {
      /* API not reachable yet, the next update will try again */
    }
  }, []);

  // Refresh the numbers and the chart at most once every 1.5 seconds, however fast payments arrive.
  const scheduleStats = useCallback(() => {
    if (statsTimer.current) return;
    statsTimer.current = setTimeout(() => {
      statsTimer.current = null;
      loadStats();
    }, 1500);
  }, [loadStats]);

  // 1) Load what is already stored in PostgreSQL, then refresh the chart every 30 seconds.
  useEffect(() => {
    (async () => {
      try {
        const [tx, al] = await Promise.all([
          fetch(`/api/transactions?limit=${FEED_SIZE}`).then((r) => r.json()),
          fetch(`/api/alerts?limit=${ALERT_SIZE}`).then((r) => r.json()),
        ]);
        if (Array.isArray(tx)) setTransactions(tx);
        if (Array.isArray(al)) setAlerts(al);
      } catch {
        /* backend not running yet */
      }
      await loadStats();
      setLoaded(true);
    })();
    const timer = setInterval(loadStats, 30000);
    return () => clearInterval(timer);
  }, [loadStats]);

  // 2) Listen for new payments pushed by the server.
  useEffect(() => {
    let ws;
    let retry;
    let ping;
    let closed = false;

    const connect = () => {
      const scheme = window.location.protocol === "https:" ? "wss" : "ws";
      ws = new WebSocket(`${scheme}://${window.location.host}/ws/live`);

      ws.onopen = () => {
        setConnected(true);
        ping = setInterval(() => ws.readyState === WebSocket.OPEN && ws.send("ping"), 20000);
      };

      ws.onmessage = (event) => {
        const msg = JSON.parse(event.data);
        if (msg.type !== "transaction") return;
        const txn = { ...msg.data, fresh: true };
        setTransactions((prev) => [txn, ...prev].slice(0, FEED_SIZE));
        if (txn.alerts.length > 0) {
          const items = txn.alerts
            .map((a) => ({ ...a, txn_ref: txn.txn_ref, amount: txn.amount, merchant: txn.merchant }))
            .reverse();
          setAlerts((prev) => [...items, ...prev].slice(0, ALERT_SIZE));
        }
        scheduleStats();
      };

      ws.onclose = () => {
        setConnected(false);
        clearInterval(ping);
        if (!closed) retry = setTimeout(connect, 2000); // reconnect automatically
      };
    };

    connect();
    return () => {
      closed = true;
      clearTimeout(retry);
      clearInterval(ping);
      clearTimeout(statsTimer.current);
      statsTimer.current = null;
      ws.close();
    };
  }, [scheduleStats]);

  return { transactions, alerts, stats, connected, loaded };
}
