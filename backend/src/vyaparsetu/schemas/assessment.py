from datetime import date
from enum import StrEnum
from typing import Any

from pydantic import AwareDatetime, Field

from vyaparsetu.schemas.common import (
    ApiMeta,
    AvailabilityStatus,
    ContractModel,
    NonNegativePaise,
    Paise,
    Provenance,
    UnknownValue,
)
from vyaparsetu.schemas.decision import ActionVerdict, CashPathPoint, CashSimulationResult


class ConfidenceLevel(StrEnum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    NOT_ENOUGH_EVIDENCE = "NOT_ENOUGH_EVIDENCE"


class HealthTileStatus(StrEnum):
    AVAILABLE = "AVAILABLE"
    UNKNOWN = "UNKNOWN"


class WarningLevel(StrEnum):
    INFO = "INFO"
    WATCH = "WATCH"
    ALERT = "ALERT"
    CRITICAL = "CRITICAL"


class ActionUrgency(StrEnum):
    IMMEDIATE = "IMMEDIATE"
    SOON = "SOON"
    ROUTINE = "ROUTINE"


class ReadinessItemStatus(StrEnum):
    MET = "MET"
    NOT_MET = "NOT_MET"
    UNKNOWN = "UNKNOWN"


class ReadinessOverallStatus(StrEnum):
    READY_ON_POLICY = "READY_ON_POLICY"
    NOT_YET = "NOT_YET"
    INDETERMINATE = "INDETERMINATE"


class StressLevel(StrEnum):
    NORMAL = "NORMAL"
    WATCH = "WATCH"
    HIGH = "HIGH"


class ConfidenceFactor(ContractModel):
    factor_id: str = Field(min_length=1)
    label: str = Field(min_length=1)
    status: str = Field(min_length=1)
    detail: str = Field(min_length=1)


class EvidenceConfidenceCard(ContractModel):
    level: ConfidenceLevel
    reasons: list[str] = Field(min_length=1)
    factors: list[ConfidenceFactor]
    policy_version: str = Field(min_length=1)


class HealthTile(ContractModel):
    tile_id: str = Field(min_length=1)
    label: str = Field(min_length=1)
    status: HealthTileStatus
    value_paise: Paise | None = None
    value_display: str | None = None
    trend: str | None = None
    provenance: Provenance | None = None
    unknown: UnknownValue | None = None
    explanation: str = Field(min_length=1)
    source_record_ids: list[str] = Field(default_factory=list)
    policy_version: str = Field(min_length=1)


class CashFlowPeriodSummary(ContractModel):
    period_label: str = Field(min_length=1)
    opening_paise: Paise
    inflows_paise: NonNegativePaise
    outflows_paise: NonNegativePaise
    transfers_excluded_paise: NonNegativePaise
    closing_paise: Paise
    source_record_ids: list[str] = Field(default_factory=list)


class Finding(ContractModel):
    id: str = Field(min_length=1)
    rule_id: str = Field(min_length=1)
    policy_version: str = Field(min_length=1)
    severity: WarningLevel
    title: str = Field(min_length=1)
    explanation: str = Field(min_length=1)
    inputs: dict[str, Any]
    source_record_ids: list[str] = Field(min_length=1)
    amount_paise: Paise | None = None
    event_date: date | None = None
    provenance: Provenance


class FindingDetailResponse(ContractModel):
    meta: ApiMeta
    revision_id: str = Field(min_length=1)
    finding: Finding
    source_rows: list[dict[str, Any]]


class CashWarning(ContractModel):
    id: str = Field(min_length=1)
    level: WarningLevel
    rule_id: str = Field(min_length=1)
    policy_version: str = Field(min_length=1)
    title: str = Field(min_length=1)
    explanation: str = Field(min_length=1)
    trigger_event: CashPathPoint | None = None
    provenance: Provenance


class AssessmentLatestResponse(ContractModel):
    meta: ApiMeta
    business_id: str = Field(min_length=1)
    revision_id: str = Field(min_length=1)
    assessed_at: AwareDatetime
    cash_flow_summary: CashFlowPeriodSummary
    health_tiles: list[HealthTile]
    evidence_confidence: EvidenceConfidenceCard
    findings: list[Finding]
    warnings: list[CashWarning]
    policy_versions: dict[str, str]


class CashForecastResponse(ContractModel):
    meta: ApiMeta
    business_id: str = Field(min_length=1)
    revision_id: str = Field(min_length=1)
    base_simulation: CashSimulationResult
    stress_simulation: CashSimulationResult
    stress_assumption_label: str = Field(min_length=1)
    warnings: list[CashWarning]
    policy_version: str = Field(min_length=1)


class ActionItem(ContractModel):
    id: str = Field(min_length=1)
    finding_ids: list[str] = Field(min_length=1)
    category: str = Field(min_length=1)
    urgency: ActionUrgency
    deadline_at: AwareDatetime | None = None
    title: str = Field(min_length=1)
    description: str = Field(min_length=1)
    policy_version: str = Field(min_length=1)


class ActionPlanResponse(ContractModel):
    meta: ApiMeta
    business_id: str = Field(min_length=1)
    revision_id: str = Field(min_length=1)
    actions: list[ActionItem]
    policy_version: str = Field(min_length=1)


class RevenueWeekPoint(ContractModel):
    week_start: date
    point_paise: NonNegativePaise
    lower_80_paise: NonNegativePaise | None = None
    upper_80_paise: NonNegativePaise | None = None
    provenance: Provenance


class RevenueForecastResponse(ContractModel):
    """F11 — Weekly accrued-sales revenue baseline with uncertainty band."""

    meta: ApiMeta
    business_id: str = Field(min_length=1)
    revision_id: str = Field(min_length=1)
    method: str = Field(min_length=1)
    history_weeks: int = Field(ge=0)
    horizon_weeks: int = Field(ge=1)
    history: list[RevenueWeekPoint]
    forecast: list[RevenueWeekPoint]
    assumptions: list[str]
    limitations: list[str]
    policy_version: str = Field(min_length=1)


class WorkingCapitalComponent(ContractModel):
    name: str = Field(min_length=1)
    status: AvailabilityStatus
    min_paise: Paise | None = None
    max_paise: Paise | None = None
    unavailable_reason: str | None = None
    source_record_ids: list[str] = Field(default_factory=list)


class WorkingCapitalResponse(ContractModel):
    """F13 — AR + observed inventory - known AP with explicit unknown/bounded handling."""

    meta: ApiMeta
    business_id: str = Field(min_length=1)
    revision_id: str = Field(min_length=1)
    status: AvailabilityStatus
    net_min_paise: Paise | None = None
    net_max_paise: Paise | None = None
    cannot_compute_reason: str | None = None
    components: list[WorkingCapitalComponent]
    policy_version: str = Field(min_length=1)


class ReadinessChecklistItem(ContractModel):
    item_id: str = Field(min_length=1)
    label: str = Field(min_length=1)
    status: ReadinessItemStatus
    explanation: str = Field(min_length=1)
    source_record_ids: list[str] = Field(default_factory=list)


class ReadinessResponse(ContractModel):
    """F16 — Versioned policy readiness checklist (explicitly not a lender score)."""

    meta: ApiMeta
    business_id: str = Field(min_length=1)
    revision_id: str = Field(min_length=1)
    overall_status: ReadinessOverallStatus
    items: list[ReadinessChecklistItem]
    disclaimer: str = Field(min_length=1)
    policy_version: str = Field(min_length=1)


class StressIndicator(ContractModel):
    indicator_id: str = Field(min_length=1)
    label: str = Field(min_length=1)
    level: StressLevel
    observed_value: str = Field(min_length=1)
    threshold_description: str = Field(min_length=1)
    explanation: str = Field(min_length=1)
    source_record_ids: list[str] = Field(default_factory=list)


class StressIndicatorsResponse(ContractModel):
    """F18 — Rule-based business-record stress indicators (not a probability of default)."""

    meta: ApiMeta
    business_id: str = Field(min_length=1)
    revision_id: str = Field(min_length=1)
    indicators: list[StressIndicator]
    disclaimer: str = Field(min_length=1)
    policy_version: str = Field(min_length=1)


class AffordabilityRequest(ContractModel):
    """F17 — Hypothetical credit parameters; never mutates the ledger."""

    annual_rate_bps: int = Field(ge=0, le=5000, description="Annual interest rate in basis points.")
    tenor_months: int = Field(ge=1, le=60)
    max_principal_paise: NonNegativePaise = 50_000_000
    cash_floor_paise: NonNegativePaise | None = None


class AffordabilityResponse(ContractModel):
    meta: ApiMeta
    business_id: str = Field(min_length=1)
    revision_id: str = Field(min_length=1)
    verdict: ActionVerdict
    provenance: Provenance = Provenance.HYPOTHETICAL
    base_max_principal_paise: NonNegativePaise | None = None
    stress_max_principal_paise: NonNegativePaise | None = None
    first_failure_event: CashPathPoint | None = None
    withheld_reason: str | None = None
    assumptions: list[str]
    disclaimer: str = Field(min_length=1)
    policy_version: str = Field(min_length=1)


class PaymentTimingPrediction(ContractModel):
    invoice_id: str = Field(min_length=1)
    expected_collection_date: date
    p_full_7d: float | None = Field(default=None, ge=0.0, le=1.0)
    provenance: Provenance = Provenance.MODEL_ESTIMATE
    exploratory: bool = True


class PaymentTimingResponse(ContractModel):
    """Optional F12 — payment timing predictions or explicit fallback metadata."""

    meta: ApiMeta
    business_id: str = Field(min_length=1)
    revision_id: str = Field(min_length=1)
    model_active: bool
    model_version: str = Field(min_length=1)
    predictions: list[PaymentTimingPrediction]
    limitations: list[str]


class AssumptionsMetaResponse(ContractModel):
    meta: ApiMeta
    business_id: str = Field(min_length=1)
    policy_versions: dict[str, str]
    operational_limits: dict[str, int]
    non_goals: list[str]
    data_notice: str = Field(min_length=1)
