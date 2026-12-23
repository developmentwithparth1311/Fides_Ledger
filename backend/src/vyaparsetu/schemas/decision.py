from datetime import date
from enum import StrEnum

from pydantic import AwareDatetime, Field

from vyaparsetu.schemas.common import (
    ApiMeta,
    ContractModel,
    NonNegativePaise,
    Paise,
    Provenance,
)
from vyaparsetu.schemas.ledger import LedgerRevision


class CashEventKind(StrEnum):
    OPENING_ADJUSTMENT = "OPENING_ADJUSTMENT"
    INVOICE_COLLECTION = "INVOICE_COLLECTION"
    REGULAR_RECEIPT = "REGULAR_RECEIPT"
    WAGES = "WAGES"
    RENT = "RENT"
    EMI = "EMI"
    SUPPLIER_PAYMENT = "SUPPLIER_PAYMENT"
    EXTENSION_FEE = "EXTENSION_FEE"
    LOAN_REPAYMENT = "LOAN_REPAYMENT"
    OTHER = "OTHER"


class CashEvent(ContractModel):
    id: str = Field(min_length=1)
    at: AwareDatetime
    amount_paise: Paise
    kind: CashEventKind
    provenance: Provenance
    source_record_ids: list[str] = Field(min_length=1)


class CashPathPoint(ContractModel):
    event_id: str = Field(min_length=1)
    at: AwareDatetime
    kind: CashEventKind
    amount_paise: Paise
    balance_after_paise: Paise
    below_floor: bool
    provenance: Provenance
    source_record_ids: list[str] = Field(min_length=1)


class CashSimulationResult(ContractModel):
    opening_paise: Paise
    cash_floor_paise: Paise
    horizon_end: AwareDatetime
    path: list[CashPathPoint]
    first_breach: CashPathPoint | None = None
    min_balance_paise: Paise
    ending_balance_paise: Paise
    policy_version: str = Field(min_length=1)
    input_version: str = Field(min_length=1)


class FeeRule(ContractModel):
    fee_paise: NonNegativePaise
    due_at: AwareDatetime
    description: str = Field(min_length=1)


class DecisionOption(ContractModel):
    id: str = Field(min_length=1)
    kind: str = Field(min_length=1)
    label: str = Field(min_length=1)
    capacity_paise: NonNegativePaise | None = None
    fee_rule: FeeRule | None = None
    latest_commit_at: AwareDatetime
    events: list[CashEvent]
    documented: bool = True
    evidence_id: str | None = None


class AllocationEntry(ContractModel):
    receipt_id: str = Field(min_length=1)
    invoice_id: str | None = None
    amount_paise: NonNegativePaise
    is_unapplied_or_advance: bool = False


class CandidateState(ContractModel):
    state_id: str = Field(min_length=1)
    label: str = Field(min_length=1)
    allocations: list[AllocationEntry] = Field(min_length=1)
    open_residuals_paise: dict[str, NonNegativePaise]
    exclusion_evidence_ids: list[str] = Field(default_factory=list)


class InformationSet(ContractModel):
    info_set_id: str = Field(min_length=1)
    guard_time: AwareDatetime
    state_ids: list[str] = Field(min_length=1)
    visible_evidence_ids: list[str] = Field(default_factory=list)
    unavailable_evidence_ids: list[str] = Field(default_factory=list)


class ActionVerdict(StrEnum):
    WORKS_IN_ALL = "WORKS_IN_ALL"
    FAILS_IN_SOME = "FAILS_IN_SOME"
    WITHHELD = "WITHHELD"
    INCOMPLETE = "INCOMPLETE"


class StateActionCell(ContractModel):
    state_id: str = Field(min_length=1)
    option_id: str = Field(min_length=1)
    stress_label: str | None = None
    passes_floor: bool
    simulation: CashSimulationResult


class OptionEvaluation(ContractModel):
    option_id: str = Field(min_length=1)
    label: str = Field(min_length=1)
    verdict: ActionVerdict
    worst_case_fee_paise: NonNegativePaise | None = None
    min_balance_across_states_paise: Paise | None = None
    first_failure_state_id: str | None = None
    first_failure_event: CashPathPoint | None = None
    withheld_reason: str | None = None


class DecisiveEvidenceInfo(ContractModel):
    evidence_id: str = Field(min_length=1)
    description: str = Field(min_length=1)
    expected_available_at: AwareDatetime
    guard_time: AwareDatetime
    available_before_guard: bool


class AmbiguityCapInfo(ContractModel):
    cap_name: str = Field(min_length=1)
    cap_limit: int = Field(ge=1)
    observed_or_bound: int = Field(ge=1)
    next_step: str = Field(min_length=1)


class AmbiguityScenarioOverride(ContractModel):
    """Request-scoped hypothetical scenario edits; never persisted to the ledger."""

    cash_floor_paise: NonNegativePaise | None = None
    extension_fee_paise: NonNegativePaise | None = None
    delay_days: int | None = Field(default=None, ge=0, le=56)
    extension_payment_date: date | None = None


class AmbiguityTestRequest(ContractModel):
    receipt_id: str = Field(min_length=1)
    horizon_days: int = Field(default=28, ge=1, le=56)
    include_default_stress: bool = True
    scenario_override: AmbiguityScenarioOverride | None = None


class AmbiguityTestResponse(ContractModel):
    meta: ApiMeta
    business_id: str = Field(min_length=1)
    revision_id: str = Field(min_length=1)
    receipt_id: str = Field(min_length=1)
    status: ActionVerdict
    is_hypothetical_override: bool = False
    states: list[CandidateState]
    information_sets: list[InformationSet]
    evaluations: list[OptionEvaluation]
    cells: list[StateActionCell]
    recommended_option_id: str | None = None
    decisive_evidence: list[DecisiveEvidenceInfo] = Field(default_factory=list)
    cap_hit: AmbiguityCapInfo | None = None
    policy_version: str = Field(min_length=1)


class EvidenceConfirmationRequest(ContractModel):
    expected_revision_id: str = Field(min_length=1)
    receipt_id: str = Field(min_length=1)
    invoice_id: str = Field(min_length=1)
    amount_paise: NonNegativePaise
    evidence_kind: str = Field(min_length=1)
    evidence_reference: str = Field(min_length=1)
    observed_at: AwareDatetime
    available_at: AwareDatetime


class EvidenceConfirmationResponse(ContractModel):
    meta: ApiMeta
    new_revision: LedgerRevision
    confirmed_application_id: str = Field(min_length=1)
    evidence_id: str = Field(min_length=1)
