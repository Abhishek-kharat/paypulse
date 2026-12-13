import re
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


def luhn_ok(number: str) -> bool:
    """Standard Luhn checksum used by all card numbers."""
    total = 0
    for i, ch in enumerate(reversed(number)):
        d = int(ch)
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


class PaymentIn(BaseModel):
    """What the checkout page (or the simulator) sends to POST /api/payments."""

    card_number: str
    merchant: str = Field(min_length=2, max_length=80)
    amount: Decimal = Field(gt=0, le=10_000_000, decimal_places=2)
    currency: str = Field(default="INR", min_length=3, max_length=3)
    country: str = Field(min_length=2, max_length=2)
    channel: Literal["ecommerce", "pos", "atm"] = "ecommerce"

    @field_validator("card_number")
    @classmethod
    def check_card(cls, v: str) -> str:
        digits = re.sub(r"[\s-]", "", v)
        if not digits.isdigit() or not 13 <= len(digits) <= 19:
            raise ValueError("Card number must be 13 to 19 digits")
        if not luhn_ok(digits):
            raise ValueError("Card number failed the Luhn check")
        return digits

    @field_validator("country", "currency")
    @classmethod
    def upper(cls, v: str) -> str:
        return v.upper()


class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    rule_code: str
    severity: str
    message: str
    created_at: datetime


class TransactionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    txn_ref: str
    card_last4: str
    card_brand: str
    merchant: str
    amount: float
    currency: str
    country: str
    channel: str
    status: str
    risk_score: int
    created_at: datetime
    alerts: list[AlertOut] = []


class AlertFeedItem(AlertOut):
    """An alert plus the transaction details needed to show it in the dashboard."""

    txn_ref: str
    amount: float
    merchant: str
