from datetime import UTC, datetime, timedelta, timezone
from itertools import permutations

import pytest

from vyaparsetu.cash_engine import CashEvent, Provenance, simulate

START = datetime(2027, 1, 1, tzinfo=UTC)


def event(id: str, day: int, amount: int) -> CashEvent:
    return CashEvent(
        id, START + timedelta(days=day), amount, "test", Provenance.MODEL_ESTIMATE, (id,)
    )


def test_order_and_floor_are_independent_of_input_order() -> None:
    events = [event("z-out", 1, -80), event("a-out", 1, -20), event("in", 1, 50)]
    expected = simulate(100, events, 60, START + timedelta(days=1))
    assert [p.event.id for p in expected.path] == ["in", "a-out", "z-out"]
    assert expected.first_breach is not None
    assert expected.first_breach.event.id == "z-out"
    assert expected.minimum_paise == expected.ending_paise == 50
    for ordering in permutations(events):
        assert simulate(100, ordering, 60, START + timedelta(days=1)) == expected


def test_timezone_horizon_and_opening_floor() -> None:
    local = START.astimezone(timezone(timedelta(hours=5, minutes=30)))
    first = CashEvent("local", local, 10, "test", Provenance.BOOKED, ("row",))
    result = simulate(20, [first, event("later", 1, -100)], 25, START)
    assert result.opening_below_floor
    assert result.first_breach is None
    assert result.minimum_paise == 20
    assert result.ending_paise == 30


def test_rejects_invalid_inputs() -> None:
    with pytest.raises(ValueError, match="timezone"):
        CashEvent("bad", datetime(2027, 1, 1), 1, "test", Provenance.BOOKED, ("r",))
    with pytest.raises(ValueError, match="duplicate"):
        simulate(1, [event("a", 0, 1), event("a", 1, 1)], 0, START)
    with pytest.raises(ValueError, match="integer"):
        simulate(True, [], 0, START)
    with pytest.raises(ValueError, match="integer"):
        simulate(0, [], -1, START)
