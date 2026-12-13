const full = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 2 });
const compact = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", notation: "compact", maximumFractionDigits: 2 });

export const inr = (n) => full.format(n);
export const inrCompact = (n) => compact.format(n);
export const clock = (iso) => new Date(iso).toLocaleTimeString("en-GB", { hour12: false });
export const hhmm = (iso) => new Date(iso).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" });

export const RULE_LABELS = {
  HIGH_AMOUNT: "High amount",
  VELOCITY: "Too many payments",
  CARD_TESTING: "Card testing",
  IMPOSSIBLE_TRAVEL: "Impossible travel",
};
