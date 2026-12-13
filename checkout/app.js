// Plain JavaScript (no framework): reads the form, calls the API, shows the result.
const form = document.getElementById("pay-form");
const history = document.getElementById("history");
const emptyNote = document.getElementById("empty");
const buttons = document.querySelectorAll("button");

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const money = (n) => "INR " + Number(n).toLocaleString("en-IN", { maximumFractionDigits: 2 });

function luhnOk(number) {
  let total = 0;
  [...number].reverse().forEach((ch, i) => {
    let d = Number(ch);
    if (i % 2 === 1) { d *= 2; if (d > 9) d -= 9; }
    total += d;
  });
  return total % 10 === 0;
}

function readForm() {
  return {
    card_number: document.getElementById("card").value.trim(),
    merchant: document.getElementById("merchant").value,
    amount: Number(document.getElementById("amount").value),
    currency: "INR",
    country: document.getElementById("country").value,
    channel: document.getElementById("channel").value,
  };
}

function show(kind, headline, detail) {
  emptyNote.hidden = true;
  const li = document.createElement("li");
  li.className = kind;
  const strong = document.createElement("strong");
  strong.textContent = headline;
  const small = document.createElement("small");
  small.textContent = detail;
  li.append(strong, small);
  history.prepend(li);
  while (history.children.length > 12) history.lastChild.remove();
}

async function sendPayment(overrides = {}) {
  const body = { ...readForm(), ...overrides };
  const digits = body.card_number.replace(/[\s-]/g, "");
  if (!/^\d{13,19}$/.test(digits) || !luhnOk(digits)) {
    show("error", "Not sent", "That card number is not valid. Try 4111 1111 1111 1111.");
    return;
  }
  if (!(body.amount > 0)) {
    show("error", "Not sent", "Enter an amount greater than zero.");
    return;
  }
  try {
    const res = await fetch("/api/payments", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await res.json();
    if (!res.ok) {
      const msg = Array.isArray(data.detail) ? data.detail[0].msg.replace("Value error, ", "") : "Server error";
      show("error", "Rejected", msg);
      return;
    }
    const rules = data.alerts.length ? data.alerts.map((a) => a.message).join(" / ") : "No fraud rules triggered";
    show(data.status, data.status, `${data.txn_ref}, ${money(data.amount)} in ${data.country}, risk ${data.risk_score}. ${rules}`);
  } catch (err) {
    show("error", "Cannot reach the API", "Is the backend running on port 8000?");
  }
}

const scenarios = {
  large: async () => sendPayment({ amount: 75000 }),
  travel: async () => {
    await sendPayment({ country: "IN", amount: 800 });
    await sleep(300);
    await sendPayment({ country: "US", amount: 800 });
  },
  burst: async () => {
    for (let i = 0; i < 6; i++) { await sendPayment({ amount: 250 + i * 40 }); await sleep(150); }
  },
  testing: async () => {
    for (const amount of [5, 12, 8, 15]) { await sendPayment({ amount }); await sleep(150); }
  },
};

async function run(task) {
  buttons.forEach((b) => (b.disabled = true));
  try { await task(); } finally { buttons.forEach((b) => (b.disabled = false)); }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  run(() => sendPayment());
});

document.querySelectorAll("[data-scenario]").forEach((btn) => {
  btn.addEventListener("click", () => run(scenarios[btn.dataset.scenario]));
});
