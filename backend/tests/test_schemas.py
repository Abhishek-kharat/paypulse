import pytest
from pydantic import ValidationError

from app.schemas import PaymentIn, luhn_ok

GOOD = {"card_number": "4111 1111 1111 1111", "merchant": "Swiggy", "amount": 499.5, "country": "in"}


def test_luhn_accepts_valid_and_rejects_invalid():
    assert luhn_ok("4111111111111111")
    assert not luhn_ok("4111111111111112")


def test_valid_payment_is_cleaned_up():
    p = PaymentIn(**GOOD)
    assert p.card_number == "4111111111111111"
    assert p.country == "IN"
    assert p.currency == "INR"


@pytest.mark.parametrize("field,value", [
    ("card_number", "4111111111111112"),
    ("card_number", "abcd"),
    ("amount", 0),
    ("amount", -5),
    ("country", "India"),
    ("channel", "fax"),
])
def test_bad_input_is_rejected(field, value):
    with pytest.raises(ValidationError):
        PaymentIn(**{**GOOD, field: value})
