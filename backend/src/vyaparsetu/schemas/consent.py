from datetime import date
from enum import StrEnum

from pydantic import AwareDatetime, Field, model_validator

from vyaparsetu.schemas.common import ApiMeta, ContractModel


class ConsentPurpose(StrEnum):
    OWNER_HEALTH_ASSESSMENT = "owner_health_assessment"
    CASH_DECISION_ANALYSIS = "cash_decision_analysis"
    LENDER_EVIDENCE_EXPORT = "lender_evidence_export"


class ConsentDataType(StrEnum):
    BANK_TRANSACTIONS = "bank_transactions"
    INVOICES = "invoices"
    RECEIPTS = "receipts"
    PAYABLES = "payables"
    INVENTORY = "inventory"
    COMMITMENTS = "commitments"
    GST_SUMMARIES = "gst_summaries"
    LENDER_EXPORT = "lender_export"


class ConsentStatus(StrEnum):
    ACTIVE = "ACTIVE"
    REVOKED = "REVOKED"
    EXPIRED = "EXPIRED"


class ConsentCreateRequest(ContractModel):
    business_id: str = Field(min_length=1)
    purpose: ConsentPurpose
    data_types: list[ConsentDataType] = Field(min_length=1)
    date_range_start: date
    date_range_end: date
    expires_at: AwareDatetime
    simulated: bool = True

    @model_validator(mode="after")
    def validate_date_range(self) -> ConsentCreateRequest:
        if self.date_range_end < self.date_range_start:
            raise ValueError("date_range_end must be on or after date_range_start")
        return self


class ConsentGrant(ContractModel):
    id: str = Field(min_length=1)
    business_id: str = Field(min_length=1)
    purpose: ConsentPurpose
    data_types: list[ConsentDataType] = Field(min_length=1)
    date_range_start: date
    date_range_end: date
    created_at: AwareDatetime
    expires_at: AwareDatetime
    revoked_at: AwareDatetime | None = None
    status: ConsentStatus
    simulated: bool = True


class ConsentResponse(ContractModel):
    meta: ApiMeta
    consent: ConsentGrant


class ConsentRevokeResponse(ContractModel):
    meta: ApiMeta
    consent: ConsentGrant
    invalidated_assessment_count: int = Field(ge=0)


class AuditEvent(ContractModel):
    """Privacy-safe audit record; never stores raw financial rows or sensitive references."""

    id: str = Field(min_length=1)
    business_id: str = Field(min_length=1)
    event_type: str = Field(min_length=1)
    actor: str = Field(min_length=1)
    occurred_at: AwareDatetime
    request_id: str = Field(min_length=1)
    revision_id: str | None = None
    consent_id: str | None = None
    summary: str = Field(min_length=1)
