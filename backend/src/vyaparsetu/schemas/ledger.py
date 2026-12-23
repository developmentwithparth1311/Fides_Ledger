from datetime import date
from enum import StrEnum

from pydantic import AwareDatetime, Field, model_validator

from vyaparsetu.schemas.common import (
    ApiMeta,
    ContractModel,
    CurrencyCode,
    NonNegativePaise,
    Paise,
)


class SettlementType(StrEnum):
    CUSTOMER_INVOICE_PAYMENT = "customer_invoice_payment"
    ADVANCE = "advance"
    UNAPPLIED = "unapplied"
    UNKNOWN = "unknown"


class BankDirection(StrEnum):
    INFLOW = "INFLOW"
    OUTFLOW = "OUTFLOW"


class IssueSeverity(StrEnum):
    ERROR = "ERROR"
    WARNING = "WARNING"
    INFO = "INFO"


class Invoice(ContractModel):
    id: str = Field(min_length=1)
    business_id: str = Field(min_length=1)
    buyer_token: str = Field(min_length=1)
    issue_date: date
    due_date: date
    currency: CurrencyCode = CurrencyCode.INR
    gross_paise: NonNegativePaise
    net_paise: NonNegativePaise
    tax_paise: NonNegativePaise
    status_flags: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_amounts_and_dates(self) -> Invoice:
        if self.due_date < self.issue_date:
            raise ValueError("due_date must be on or after issue_date")
        if self.net_paise + self.tax_paise != self.gross_paise:
            raise ValueError("net_paise + tax_paise must equal gross_paise")
        return self


class Receipt(ContractModel):
    """Receipt linked 1-to-1 to a cash_movement_id so cash is never double-counted."""

    id: str = Field(min_length=1)
    business_id: str = Field(min_length=1)
    effective_at: AwareDatetime
    recorded_at: AwareDatetime
    amount_paise: NonNegativePaise
    currency: CurrencyCode = CurrencyCode.INR
    cash_movement_id: str = Field(
        min_length=1,
        description="Links receipt to exactly one BankTxn or non-bank cash movement.",
    )
    settlement_type: SettlementType = SettlementType.UNKNOWN
    source: str = Field(min_length=1)
    observed_at: AwareDatetime
    available_at: AwareDatetime


class ReceiptApplication(ContractModel):
    id: str = Field(min_length=1)
    receipt_id: str = Field(min_length=1)
    invoice_id: str = Field(min_length=1)
    amount_paise: NonNegativePaise
    verified: bool
    evidence_id: str | None = None
    observed_at: AwareDatetime
    available_at: AwareDatetime


class BankTxn(ContractModel):
    id: str = Field(min_length=1)
    account_token: str = Field(min_length=1)
    ts: AwareDatetime
    posting_date: date
    direction: BankDirection
    amount_paise: Paise
    booked: bool = True
    cash_movement_id: str = Field(min_length=1)
    masked_ref: str = Field(default="")
    source_hash: str = Field(min_length=1)
    is_internal_transfer: bool = False


class Evidence(ContractModel):
    id: str = Field(min_length=1)
    kind: str = Field(min_length=1)
    supports: str = Field(min_length=1)
    observed_at: AwareDatetime
    available_at: AwareDatetime
    source_record_ids: list[str] = Field(min_length=1)


class Payable(ContractModel):
    id: str = Field(min_length=1)
    business_id: str = Field(min_length=1)
    supplier_token: str = Field(min_length=1)
    issue_date: date
    due_date: date | None = None
    currency: CurrencyCode = CurrencyCode.INR
    amount_paise: NonNegativePaise
    paid_paise: NonNegativePaise = 0


class InventorySnapshot(ContractModel):
    id: str = Field(min_length=1)
    business_id: str = Field(min_length=1)
    as_of_date: date
    value_paise: NonNegativePaise
    currency: CurrencyCode = CurrencyCode.INR
    observed_at: AwareDatetime
    available_at: AwareDatetime
    source: str = Field(min_length=1)


class Commitment(ContractModel):
    id: str = Field(min_length=1)
    business_id: str = Field(min_length=1)
    kind: str = Field(min_length=1)
    due_at: AwareDatetime
    amount_paise: NonNegativePaise
    currency: CurrencyCode = CurrencyCode.INR
    documented: bool = True
    evidence_id: str | None = None


class GstMonthlySummary(ContractModel):
    id: str = Field(min_length=1)
    business_id: str = Field(min_length=1)
    period_ym: str = Field(pattern=r"^\d{4}-\d{2}$")
    outward_taxable_paise: NonNegativePaise
    tax_paise: NonNegativePaise
    currency: CurrencyCode = CurrencyCode.INR
    observed_at: AwareDatetime
    available_at: AwareDatetime


class LedgerRevision(ContractModel):
    id: str = Field(min_length=1)
    business_id: str = Field(min_length=1)
    revision_no: int = Field(ge=1)
    created_at: AwareDatetime
    available_at: AwareDatetime
    source_hashes: dict[str, str]
    parent_revision_id: str | None = None


class ValidationIssue(ContractModel):
    issue_code: str = Field(pattern=r"^PI-\d{2}$")
    severity: IssueSeverity
    source_file: str | None = None
    row_index: int | None = Field(default=None, ge=1)
    record_id: str | None = None
    message: str = Field(min_length=1)


class ImportPreviewResponse(ContractModel):
    meta: ApiMeta
    business_id: str = Field(min_length=1)
    can_commit: bool
    row_counts: dict[str, int]
    source_hashes: dict[str, str]
    issues: list[ValidationIssue]


class ImportCommitResponse(ContractModel):
    meta: ApiMeta
    revision: LedgerRevision
    row_counts: dict[str, int]
    issues: list[ValidationIssue]


class WorkspaceSummaryResponse(ContractModel):
    meta: ApiMeta
    business_id: str = Field(min_length=1)
    business_name: str = Field(min_length=1)
    persona: str = Field(min_length=1)
    cash_floor_paise: NonNegativePaise
    active_consent_id: str | None = None
    latest_revision: LedgerRevision | None = None
    record_counts: dict[str, int]
