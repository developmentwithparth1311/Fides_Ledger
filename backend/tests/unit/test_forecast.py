from datetime import UTC, datetime, timedelta

import pytest

from vyaparsetu.assessment.forecast import WarningLevel, WarningPolicy, forecast
from vyaparsetu.cash_engine import CashEvent, Provenance, simulate

START = datetime(2027, 1, 1, tzinfo=UTC)
POLICY = WarningPolicy(watch_buffer_paise=20, critical_within=timedelta(days=3))


def event(day: int, amount: int, hypothetical: bool = False) -> CashEvent:
    return CashEvent(
        "bill",
        START + timedelta(days=day),
        amount,
        "bill",
        Provenance.HYPOTHETICAL if hypothetical else Provenance.VERIFIED_COMMITMENT,
        ("row",),
    )


@pytest.mark.parametrize(
    ("day", "amount", "level"),
    [
        (5, -10, WarningLevel.INFO),
        (5, -35, WarningLevel.WATCH),
        (5, -60, WarningLevel.ALERT),
        (2, -60, WarningLevel.CRITICAL),
    ],
)
def test_warning_levels_and_replay(day: int, amount: int, level: WarningLevel) -> None:
    bill = event(day, amount)
    result = forecast(
        as_of=START,
        horizon_end=START + timedelta(days=10),
        opening_paise=100,
        floor_paise=50,
        events=(bill,),
        policy=POLICY,
    )
    assert result.base_warning.level == level
    assert result.base == simulate(100, (bill,), 50, START + timedelta(days=10))
    assert result.base_warning.event_id == bill.id
    assert result.base_warning.source_record_ids == ("row",)


def test_stress_replaces_event_and_floor_changes_warning() -> None:
    args = dict(
        as_of=START,
        horizon_end=START + timedelta(days=10),
        opening_paise=100,
        events=(event(5, -10),),
        stress_events=(event(2, -60, True),),
        policy=POLICY,
    )
    result = forecast(**args, floor_paise=50)
    assert result.base.ending_paise == 90
    assert result.stress.ending_paise == 40
    assert result.stress_warning.level == WarningLevel.CRITICAL
    assert forecast(**args, floor_paise=95).base_warning.level == WarningLevel.ALERT


def test_booked_movements_and_unlabelled_stress_are_rejected() -> None:
    args = dict(
        as_of=START, horizon_end=START + timedelta(days=10), opening_paise=100, floor_paise=50
    )
    with pytest.raises(ValueError, match="booked"):
        forecast(**args, events=(event(5, -10),), booked_movement_ids=frozenset({"row"}))
    with pytest.raises(ValueError, match="HYPOTHETICAL"):
        forecast(**args, events=(), stress_events=(event(5, -10),))
