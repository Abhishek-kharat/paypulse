# PayPulse: real-time payment monitor

Card payments come in through a plain HTML/CSS/JavaScript checkout page (or a traffic simulator),
a FastAPI backend scores each one with four fraud rules and stores it in PostgreSQL, and a React
dashboard shows everything live over a WebSocket.

```
Checkout page / Simulator --> POST /api/payments --> FastAPI --> PostgreSQL
                                                        |  (fraud rules)
React dashboard <------ WebSocket /ws/live -------------+
```

## Run it (Windows PowerShell)

Needs Python 3.12 or 3.13, Node.js LTS and PostgreSQL. Create an empty database named `paypulse` first.

Terminal 1, backend:

    cd backend
    python -m venv venv
    .\venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    copy .env.example .env        (then put your PostgreSQL password in .env)
    uvicorn app.main:app --reload --port 8000

Terminal 2, dashboard:

    cd dashboard
    npm install
    npm run dev                   (open http://localhost:5173)

Test checkout page: http://localhost:8000/checkout/
API docs: http://localhost:8000/docs

Terminal 3, fake traffic (optional): `python simulate.py --rate 2` from the backend folder.
Unit tests: `python -m pytest -q` from the backend folder.

## Fraud rules

| Rule | Fires when | Risk points |
|---|---|---|
| HIGH_AMOUNT | one payment of INR 50,000 or more | 40 |
| VELOCITY | 5 payments on one card within 60 seconds | 50 |
| CARD_TESTING | 3 tiny payments (INR 50 or less) within 60 seconds | 35 |
| IMPOSSIBLE_TRAVEL | same card used in two countries within 10 minutes | 45 |

Score 30 or more is flagged, 70 or more is declined. Card numbers are never stored,
only a one-way token and the last four digits.
