"""Pure, deterministic cash-path calculation."""

from collections.abc import Sequence
from datetime import datetime

from vyaparsetu.cash_engine.models import (
    CashEvent,
    CashPoint,
    CashSimulationResult,
    require_paise,
    utc,
)


def simulate(
    opening_paise: int,
    events: Sequence[CashEvent],
    cash_floor_paise: int,
    horizon_end: datetime,
    *,
    input_version: str = "cash-input-v1",
) -> CashSimulationResult:
    """Apply events through the inclusive horizon; test the floor after each event.

    The caller supplies the booked opening balance and only subsequent movements.
    Equal-time inflows precede outflows, with IDs breaking remaining ties.
    """
    require_paise(opening_paise)
    require_paise(cash_floor_paise, nonnegative=True)
    if not input_version:
        raise ValueError("input version must be present")
    end = utc(horizon_end)
    ids: set[str] = set()
    for event in events:
        if event.id in ids:
            raise ValueError(f"duplicate cash event ID: {event.id}")
        ids.add(event.id)
    ordered = sorted(
        (event for event in events if utc(event.at) <= end),
        key=lambda event: (utc(event.at), event.amount_paise < 0, event.id),
    )
    balance = minimum = opening_paise
    first_breach = None
    path: list[CashPoint] = []
    for event in ordered:
        balance += event.amount_paise
        minimum = min(minimum, balance)
        point = CashPoint(event, balance)
        path.append(point)
        if balance < cash_floor_paise and first_breach is None:
            first_breach = point
    return CashSimulationResult(
        tuple(path),
        first_breach,
        opening_paise < cash_floor_paise,
        minimum,
        balance,
        input_version=input_version,
    )
