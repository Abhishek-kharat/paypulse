"""Fraud rules. Pure functions only (no database, no web), so they are easy to unit test."""
from dataclasses import dataclass
from datetime import datetime, timedelta

HIGH_AMOUNT = 50_000       # INR: a single payment at or above this is suspicious
VELOCITY_COUNT = 5         # this many payments on one card within 60 seconds
CARD_TESTING_COUNT = 3     # this many tiny payments within 60 seconds
TINY_AMOUNT = 50           # INR: what counts as a "tiny" probing payment
TRAVEL_WINDOW = timedelta(minutes=10)

DECLINE_AT = 70
FLAG_AT = 30


@dataclass
class Past:
    """A previous transaction on the same card, as read from the database."""
    created_at: datetime
    country: str
    amount: float


@dataclass
class Hit:
    code: str
    severity: str
    points: int
    message: str


def evaluate(amount: float, country: str, history: list[Past], now: datetime) -> list[Hit]:
    hits: list[Hit] = []
    last_minute = [p for p in history if now - p.created_at <= timedelta(seconds=60)]

    if amount >= HIGH_AMOUNT:
        hits.append(Hit("HIGH_AMOUNT", "high", 40,
                        f"Amount INR {amount:,.0f} is at or above the INR {HIGH_AMOUNT:,} limit"))

    if len(last_minute) + 1 >= VELOCITY_COUNT:
        hits.append(Hit("VELOCITY", "high", 50,
                        f"{len(last_minute) + 1} payments on one card within 60 seconds"))

    tiny = [p for p in last_minute if p.amount <= TINY_AMOUNT]
    if amount <= TINY_AMOUNT and len(tiny) + 1 >= CARD_TESTING_COUNT:
        hits.append(Hit("CARD_TESTING", "medium", 35,
                        f"{len(tiny) + 1} tiny payments in 60 seconds, possible card testing"))

    elsewhere = [p for p in history
                 if p.country != country and now - p.created_at <= TRAVEL_WINDOW]
    if elsewhere:
        hits.append(Hit("IMPOSSIBLE_TRAVEL", "high", 45,
                        f"Card used in {elsewhere[-1].country} and {country} within 10 minutes"))

    return hits


def score_of(hits: list[Hit]) -> int:
    return min(100, sum(h.points for h in hits))


def status_of(score: int) -> str:
    if score >= DECLINE_AT:
        return "declined"
    if score >= FLAG_AT:
        return "flagged"
    return "approved"
