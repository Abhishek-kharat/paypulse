from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import Depends, FastAPI, Query, WebSocket, WebSocketDisconnect
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session, selectinload

from .database import Base, engine, get_db
from .models import Alert, Transaction
from .schemas import AlertFeedItem, PaymentIn, TransactionOut
from .service import process_payment
from .ws import manager

CHECKOUT_DIR = Path(__file__).resolve().parents[2] / "checkout"
WINDOW_MINUTES = 30


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)  # creates the tables on first start
    yield


app = FastAPI(title="PayPulse API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected"}


@app.post("/api/payments", response_model=TransactionOut, status_code=201)
async def create_payment(payload: PaymentIn):
    # Database work is blocking, so run it in a worker thread to keep the server responsive.
    txn = await run_in_threadpool(process_payment, payload)
    await manager.broadcast({"type": "transaction", "data": txn.model_dump(mode="json")})
    return txn


@app.get("/api/transactions", response_model=list[TransactionOut])
def list_transactions(limit: int = Query(25, ge=1, le=200), db: Session = Depends(get_db)):
    stmt = (
        select(Transaction)
        .options(selectinload(Transaction.alerts))
        .order_by(Transaction.id.desc())
        .limit(limit)
    )
    return db.scalars(stmt).all()


@app.get("/api/alerts", response_model=list[AlertFeedItem])
def list_alerts(limit: int = Query(20, ge=1, le=200), db: Session = Depends(get_db)):
    rows = db.execute(
        select(Alert, Transaction.txn_ref, Transaction.amount, Transaction.merchant)
        .join(Transaction, Alert.transaction_id == Transaction.id)
        .order_by(Alert.id.desc())
        .limit(limit)
    ).all()
    return [
        AlertFeedItem(
            id=a.id, rule_code=a.rule_code, severity=a.severity, message=a.message,
            created_at=a.created_at, txn_ref=ref, amount=float(amount), merchant=merchant,
        )
        for a, ref, amount, merchant in rows
    ]


@app.get("/api/stats")
def stats(db: Session = Depends(get_db)):
    total, volume = db.execute(
        select(func.count(Transaction.id), func.coalesce(func.sum(Transaction.amount), 0))
    ).one()
    by_status = {
        s: c for s, c in db.execute(select(Transaction.status, func.count()).group_by(Transaction.status))
    }
    alert_total = db.scalar(select(func.count(Alert.id))) or 0
    by_rule = [
        {"rule": r, "count": c}
        for r, c in db.execute(
            select(Alert.rule_code, func.count()).group_by(Alert.rule_code).order_by(func.count().desc())
        )
    ]

    # Payments per minute for the last 30 minutes, with empty minutes filled in as zero.
    now = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    since = now - timedelta(minutes=WINDOW_MINUTES - 1)
    minute = func.date_trunc("minute", Transaction.created_at)
    rows = db.execute(
        select(minute, func.count(), func.count().filter(Transaction.status != "approved"))
        .where(Transaction.created_at >= since)
        .group_by(minute)
    ).all()
    lookup = {m: (c, f) for m, c, f in rows}
    series = []
    for i in range(WINDOW_MINUTES):
        t = since + timedelta(minutes=i)
        count, flagged = lookup.get(t, (0, 0))
        series.append({"minute": t.isoformat(), "count": count, "flagged": flagged})

    approved = by_status.get("approved", 0)
    return {
        "total": total,
        "volume": float(volume),
        "approved": approved,
        "flagged": by_status.get("flagged", 0),
        "declined": by_status.get("declined", 0),
        "approval_rate": round(approved / total * 100, 1) if total else 0,
        "alerts": alert_total,
        "by_rule": by_rule,
        "per_minute": series,
    }


@app.websocket("/ws/live")
async def live(ws: WebSocket):
    await manager.connect(ws)
    try:
        while True:
            await ws.receive_text()  # the dashboard sends "ping" now and then to keep the link open
    except WebSocketDisconnect:
        manager.disconnect(ws)


# The plain HTML/CSS/JavaScript checkout page is served at http://localhost:8000/checkout/
app.mount("/checkout", StaticFiles(directory=CHECKOUT_DIR, html=True), name="checkout")
