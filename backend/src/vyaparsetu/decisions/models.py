"""Typed inputs and outputs for bounded, evidence-preserving decisions."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum

from vyaparsetu.cash_engine.models import CashEvent, CashSimulationResult, Provenance


@dataclass(frozen=True, slots=True, order=True)
class Allocation:
    receipt_id: str
    invoice_id: str
    amount_paise: int


@dataclass(frozen=True, slots=True)
class Invoice:
    id: str
    buyer_token: str
    issued_at: datetime
    open_paise: int
    expected_at: datetime | None
    stress_at: datetime | None = None
    currency: str = "INR"
    expected_provenance: Provenance = Provenance.MODEL_ESTIMATE
    reference: str | None = None
    due_at: datetime | None = None
    promised_at: datetime | None = None
    buyer_delay: timedelta = timedelta(0)


@dataclass(frozen=True, slots=True)
class Receipt:
    id: str
    buyer_token: str | None
    effective_at: datetime
    amount_paise: int
    cash_movement_id: str
    currency: str = "INR"
    # Additional explicitly supported splits, each covering the unanchored remainder.
    splits: tuple[tuple[Allocation, ...], ...] = ()
    invoice_reference: str | None = None
    # Enable arbitrary paise-level splits when the source permits them.
    allow_split: bool = False


class EvidenceKind(StrEnum):
    SETTLEMENT_ONLY = "SETTLEMENT_ONLY"
    VERIFIED_ALLOCATION = "VERIFIED_ALLOCATION"
    REMITTANCE_SIGNAL = "REMITTANCE_SIGNAL"


@dataclass(frozen=True, slots=True)
class Evidence:
    id: str
    kind: EvidenceKind
    receipt_id: str
    observed_at: datetime
    available_at: datetime
    allocations: tuple[Allocation, ...] = ()
    source_record_ids: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class FeeRule:
    """Fixed fee plus basis points on a specified amount or open invoice residuals."""

    fixed_paise: int = 0
    basis_points: int = 0
    basis_paise: int | None = None
    residual_invoice_ids: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class DecisionOption:
    id: str
    latest_commit_at: datetime | None
    events: tuple[CashEvent, ...]
    fee_paise: int | None
    fee_at: datetime | None = None
    documented: bool = True
    fee_rule: FeeRule | None = None


@dataclass(frozen=True, slots=True)
class State:
    id: str
    allocations: tuple[Allocation, ...]
    unapplied: tuple[tuple[str, int], ...]
    evidence_ids: tuple[str, ...] = ()


class Verdict(StrEnum):
    WORKS_IN_ALL = "WORKS_IN_ALL"
    FAILS_IN_SOME = "FAILS_IN_SOME"
    WITHHELD = "WITHHELD"
    INCOMPLETE = "INCOMPLETE"


@dataclass(frozen=True, slots=True)
class StateRun:
    state_id: str
    variant: str
    simulation: CashSimulationResult
    fee_paise: int = 0


@dataclass(frozen=True, slots=True)
class EvidenceTiming:
    evidence_id: str
    available_at: datetime
    by_deadline: bool
    matching_state_ids: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class OptionResult:
    option_id: str
    verdict: Verdict
    runs: tuple[StateRun, ...] = ()
    information_sets: tuple[tuple[str, ...], ...] = ()
    first_failure: StateRun | None = None
    worst_fee_paise: int | None = None
    reason: str | None = None
    decisive_evidence: tuple[EvidenceTiming, ...] = ()


@dataclass(frozen=True, slots=True)
class LimitDetails:
    cap: str
    limit: int
    observed: int
    next_step: str = "Narrow the request and retry."


@dataclass(frozen=True, slots=True)
class DecisionResult:
    status: str
    states: tuple[State, ...] = ()
    options: tuple[OptionResult, ...] = ()
    selected_option_id: str | None = None
    evidence: tuple[Evidence, ...] = ()
    reason: str | None = None
    policy_version: str = "decision-v1"
    limit: LimitDetails | None = None
