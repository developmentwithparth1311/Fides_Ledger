"""Base/stress cash forecasts and transparent, configurable warning rules."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum

from vyaparsetu.cash_engine import CashEvent, CashSimulationResult, Provenance, simulate
from vyaparsetu.cash_engine.models import require_paise, utc


class WarningLevel(StrEnum):
    INFO = "Info"
    WATCH = "Watch"
    ALERT = "Alert"
    CRITICAL = "Critical"


@dataclass(frozen=True, slots=True)
class WarningPolicy:
    """Prototype thresholds; configurable until the shared policy is finalized."""

    version: str = "warnings-v1"
    watch_buffer_paise: int = 1_000_000
    critical_within: timedelta = timedelta(days=3)

    def __post_init__(self) -> None:
        require_paise(self.watch_buffer_paise, nonnegative=True)
        if self.critical_within < timedelta(0):
            raise ValueError("critical interval must be nonnegative")


DEFAULT_WARNING_POLICY = WarningPolicy()


@dataclass(frozen=True, slots=True)
class ForecastWarning:
    level: WarningLevel
    reason: str
    event_id: str | None
    at: datetime | None
    balance_paise: int
    floor_paise: int
    source_record_ids: tuple[str, ...]
    policy_version: str


@dataclass(frozen=True, slots=True)
class Forecast:
    base: CashSimulationResult
    stress: CashSimulationResult
    base_warning: ForecastWarning
    stress_warning: ForecastWarning


def warning_for(
    result: CashSimulationResult,
    *,
    opening_paise: int,
    floor_paise: int,
    as_of: datetime,
    policy: WarningPolicy,
) -> ForecastWarning:
    start = utc(as_of)
    if result.opening_below_floor:
        return ForecastWarning(
            WarningLevel.CRITICAL,
            "Opening cash is below the owner floor.",
            None,
            start,
            opening_paise,
            floor_paise,
            (),
            policy.version,
        )
    if result.first_breach is not None:
        point = result.first_breach
        level = (
            WarningLevel.CRITICAL
            if utc(point.event.at) - start <= policy.critical_within
            else WarningLevel.ALERT
        )
        return ForecastWarning(
            level,
            "A forecast event takes cash below the owner floor.",
            point.event.id,
            point.event.at,
            point.balance_paise,
            floor_paise,
            point.event.source_record_ids,
            policy.version,
        )
    low = min(result.path, key=lambda p: p.balance_paise, default=None)
    if low is not None and low.balance_paise < opening_paise:
        balance = low.balance_paise
        event_id, at, sources = low.event.id, low.event.at, low.event.source_record_ids
    else:
        balance, event_id, at, sources = opening_paise, None, start, ()
    level = (
        WarningLevel.WATCH
        if balance < floor_paise + policy.watch_buffer_paise
        else WarningLevel.INFO
    )
    reason = (
        "Cash approaches the owner floor."
        if level == WarningLevel.WATCH
        else "Cash remains above the warning buffer."
    )
    return ForecastWarning(
        level, reason, event_id, at, balance, floor_paise, sources, policy.version
    )


def forecast(
    *,
    as_of: datetime,
    horizon_end: datetime,
    opening_paise: int,
    floor_paise: int,
    events: Sequence[CashEvent],
    stress_events: Sequence[CashEvent] = (),
    booked_movement_ids: frozenset[str] = frozenset(),
    policy: WarningPolicy = DEFAULT_WARNING_POLICY,
) -> Forecast:
    """Stress events replace matching IDs or add explicit hypothetical movements.

    The opening balance includes booked cash. Historical movements and previously
    booked receipt IDs must never be supplied as future forecast events.
    """
    start, end = utc(as_of), utc(horizon_end)
    if end < start:
        raise ValueError("horizon must not precede as_of")
    for event in (*events, *stress_events):
        if utc(event.at) < start:
            raise ValueError("historical movements belong in opening cash")
        if booked_movement_ids.intersection(event.source_record_ids):
            raise ValueError("booked movement cannot be forecast again")
    if any(e.provenance != Provenance.HYPOTHETICAL for e in stress_events):
        raise ValueError("stress overrides must be labelled HYPOTHETICAL")
    if len({e.id for e in stress_events}) != len(stress_events):
        raise ValueError("duplicate stress event ID")
    base = simulate(opening_paise, events, floor_paise, end)
    combined = {e.id: e for e in events}
    combined.update({e.id: e for e in stress_events})
    stress = simulate(opening_paise, tuple(combined.values()), floor_paise, end)

    def assess(result: CashSimulationResult) -> ForecastWarning:
        return warning_for(
            result, opening_paise=opening_paise, floor_paise=floor_paise, as_of=start, policy=policy
        )

    return Forecast(base, stress, assess(base), assess(stress))
