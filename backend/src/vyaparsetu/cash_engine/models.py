"""Immutable cash simulation contracts. Amounts are integer INR paise."""

from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum


class Provenance(StrEnum):
    BOOKED = "BOOKED"
    VERIFIED_COMMITMENT = "VERIFIED_COMMITMENT"
    MODEL_ESTIMATE = "MODEL_ESTIMATE"
    HYPOTHETICAL = "HYPOTHETICAL"


def utc(value: datetime) -> datetime:
    """Normalize an aware timestamp for comparison without changing source records."""
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("timestamps must include a timezone")
    return value.astimezone(UTC)


def require_paise(value: int, *, nonnegative: bool = False) -> None:
    if type(value) is not int or (nonnegative and value < 0):
        raise ValueError("amount must be integer paise" + (" >= 0" if nonnegative else ""))


@dataclass(frozen=True, slots=True)
class CashEvent:
    id: str
    at: datetime
    amount_paise: int
    kind: str
    provenance: Provenance
    source_record_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        utc(self.at)
        require_paise(self.amount_paise)
        if not self.id or not self.kind or not self.source_record_ids:
            raise ValueError("cash events require an ID, kind, and source references")
        if not isinstance(self.provenance, Provenance):
            raise ValueError("invalid event provenance")


@dataclass(frozen=True, slots=True)
class CashPoint:
    event: CashEvent
    balance_paise: int


@dataclass(frozen=True, slots=True)
class CashSimulationResult:
    path: tuple[CashPoint, ...]
    first_breach: CashPoint | None
    opening_below_floor: bool
    minimum_paise: int
    ending_paise: int
    policy_version: str = "cash-v1"
    input_version: str = "cash-input-v1"

    @property
    def breached(self) -> bool:
        return self.opening_below_floor or self.first_breach is not None
