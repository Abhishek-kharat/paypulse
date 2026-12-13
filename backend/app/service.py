import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from .config import CARD_TOKEN_SECRET
from .database import SessionLocal
from .models import Alert, Transaction
from .rules import TRAVEL_WINDOW, Past, evaluate, score_of, status_of
from .schemas import PaymentIn, TransactionOut

BRANDS = {"4": "Visa", "5": "Mastercard", "6": "RuPay", "3": "Amex"}


def make_token(card_number: str) -> str:
    """One-way token (HMAC-SHA256). The same card always gives the same token,
    but the card number cannot be recovered from it."""
    return hmac.new(CARD_TOKEN_SECRET.encode(), card_number.encode(), hashlib.sha256).hexdigest()[:24]


def process_payment(payload: PaymentIn) -> TransactionOut:
    """Score one payment, save it with any alerts, and return it."""
    now = datetime.now(timezone.utc)
    pan = payload.card_number            # lives only in this function, never saved or logged
    token = make_token(pan)

    with SessionLocal() as db:
        rows = db.execute(
            select(Transaction.created_at, Transaction.country, Transaction.amount)
            .where(Transaction.card_token == token,
                   Transaction.created_at >= now - TRAVEL_WINDOW)
            .order_by(Transaction.created_at)
        ).all()
        history = [Past(r.created_at, r.country, float(r.amount)) for r in rows]

        hits = evaluate(float(payload.amount), payload.country, history, now)
        score = score_of(hits)

        txn = Transaction(
            txn_ref="TXN" + secrets.token_hex(5).upper(),
            card_token=token,
            card_last4=pan[-4:],
            card_brand=BRANDS.get(pan[0], "Card"),
            merchant=payload.merchant,
            amount=payload.amount,
            currency=payload.currency,
            country=payload.country,
            channel=payload.channel,
            status=status_of(score),
            risk_score=score,
            created_at=now,
            alerts=[Alert(rule_code=h.code, severity=h.severity, message=h.message, created_at=now)
                    for h in hits],
        )
        db.add(txn)
        db.commit()
        db.refresh(txn)
        return TransactionOut.model_validate(txn)
