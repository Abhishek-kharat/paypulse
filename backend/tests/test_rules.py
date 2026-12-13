from datetime import datetime, timedelta, timezone

from app.rules import Past, evaluate, score_of, status_of

NOW = datetime(2026, 12, 13, 10, 0, 0, tzinfo=timezone.utc)


def past(seconds_ago, country="IN", amount=500.0):
    return Past(NOW - timedelta(seconds=seconds_ago), country, amount)


def codes(hits):
    return {h.code for h in hits}


def test_normal_payment_is_approved():
    hits = evaluate(1200, "IN", [], NOW)
    assert hits == []
    assert status_of(score_of(hits)) == "approved"


def test_high_amount_is_flagged():
    hits = evaluate(75_000, "IN", [], NOW)
    assert codes(hits) == {"HIGH_AMOUNT"}
    assert status_of(score_of(hits)) == "flagged"


def test_velocity_fires_on_fifth_payment_in_a_minute():
    history = [past(s) for s in (50, 40, 30, 20)]
    assert "VELOCITY" in codes(evaluate(500, "IN", history, NOW))
    assert "VELOCITY" not in codes(evaluate(500, "IN", history[:3], NOW))


def test_old_payments_do_not_count_for_velocity():
    history = [past(s) for s in (300, 280, 260, 240)]
    assert "VELOCITY" not in codes(evaluate(500, "IN", history, NOW))


def test_card_testing_needs_three_tiny_payments():
    history = [past(30, amount=5), past(10, amount=8)]
    assert "CARD_TESTING" in codes(evaluate(10, "IN", history, NOW))
    assert "CARD_TESTING" not in codes(evaluate(900, "IN", history, NOW))


def test_impossible_travel_when_country_changes_within_ten_minutes():
    assert "IMPOSSIBLE_TRAVEL" in codes(evaluate(500, "US", [past(120, country="IN")], NOW))
    assert "IMPOSSIBLE_TRAVEL" not in codes(evaluate(500, "US", [past(1200, country="IN")], NOW))


def test_big_amount_in_new_country_is_declined():
    hits = evaluate(90_000, "US", [past(60, country="IN")], NOW)
    assert score_of(hits) == 85
    assert status_of(score_of(hits)) == "declined"


def test_score_is_capped_at_100():
    history = [past(s, country="IN") for s in (50, 40, 30, 20)]
    assert score_of(evaluate(90_000, "US", history, NOW)) == 100
