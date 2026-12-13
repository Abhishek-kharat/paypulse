"""Traffic simulator: sends a steady stream of fake card payments to the API.

Usage (from the backend folder, with the API running):
    python simulate.py                 # about 1 payment per second, runs until Ctrl+C
    python simulate.py --rate 3        # about 3 payments per second
    python simulate.py --count 200     # stop after 200 payments

About 11 percent of the traffic is deliberately suspicious so the fraud rules fire:
card bursts, card testing, a card used in two countries, and very large payments.
All card numbers are randomly generated and are not real cards.
"""
import argparse
import random
import sys
import time

import requests

API = "http://localhost:8000/api/payments"
MERCHANTS = ["Swiggy", "Zomato", "BigBasket", "Flipkart", "Amazon India", "IRCTC",
             "BookMyShow", "Myntra", "Uber India", "Reliance Digital", "Apollo Pharmacy", "Croma"]
sent = 0


def make_card(prefix: str = "4", length: int = 16) -> str:
    """Build a random card number that passes the Luhn check."""
    digits = [int(c) for c in prefix] + [random.randint(0, 9) for _ in range(length - len(prefix) - 1)]
    total = 0
    for i, d in enumerate(reversed(digits)):
        if i % 2 == 0:  # these digits get doubled once the check digit is added at the end
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return "".join(map(str, digits)) + str((10 - total % 10) % 10)


CARDS = [(make_card(random.choice(["4", "51", "6"])), "IN") for _ in range(36)]
CARDS += [(make_card("4"), random.choice(["US", "GB", "SG"])) for _ in range(4)]


def pay(card: tuple, amount: float, country: str | None = None, merchant: str | None = None) -> None:
    global sent
    number, home = card
    body = {
        "card_number": number,
        "merchant": merchant or random.choice(MERCHANTS),
        "amount": round(amount, 2),
        "currency": "INR",
        "country": country or home,
        "channel": random.choice(["ecommerce", "ecommerce", "pos"]),
    }
    try:
        r = requests.post(API, json=body, timeout=5)
    except requests.ConnectionError:
        sys.exit("Cannot reach the API at localhost:8000. Start the backend first.")
    if r.status_code != 201:
        print("Rejected:", r.status_code, r.text[:120])
        return
    d = r.json()
    sent += 1
    rules = ", ".join(a["rule_code"] for a in d["alerts"])
    print(f"{d['txn_ref']}  {d['status']:<9} INR {d['amount']:>10,.2f}  risk {d['risk_score']:>3}  {rules}")


def normal(card):
    pay(card, min(random.lognormvariate(6.5, 1.0), 40_000))


def burst(card):            # triggers VELOCITY
    for _ in range(6):
        pay(card, random.uniform(200, 1500))
        time.sleep(0.15)


def card_testing(card):     # triggers CARD_TESTING
    for _ in range(4):
        pay(card, random.uniform(1, 20))
        time.sleep(0.15)


def travel(card):           # triggers IMPOSSIBLE_TRAVEL
    pay(card, random.uniform(300, 3000))
    time.sleep(0.3)
    pay(card, random.uniform(300, 3000), country=random.choice(["US", "AE", "SG", "GB"]))


def big(card):              # triggers HIGH_AMOUNT
    pay(card, random.uniform(50_000, 150_000))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rate", type=float, default=1.0, help="average payments per second")
    ap.add_argument("--count", type=int, default=None, help="stop after this many payments")
    args = ap.parse_args()

    print(f"Sending about {args.rate} payment(s) per second. Press Ctrl+C to stop.")
    try:
        while args.count is None or sent < args.count:
            card = random.choice(CARDS)
            roll = random.random()
            if roll < 0.03:
                burst(card)
            elif roll < 0.05:
                card_testing(card)
            elif roll < 0.08:
                travel(card)
            elif roll < 0.11:
                big(card)
            else:
                normal(card)
            time.sleep(random.expovariate(args.rate))
    except KeyboardInterrupt:
        print(f"\nStopped after {sent} payments.")


if __name__ == "__main__":
    main()
