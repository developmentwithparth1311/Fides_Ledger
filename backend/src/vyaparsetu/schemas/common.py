from enum import StrEnum
from typing import Annotated, Any

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StrictInt

SCHEMA_VERSION = "1.0.0"

Paise = Annotated[
    StrictInt,
    Field(description="Signed integer amount in paise (1 INR = 100 paise)."),
]
NonNegativePaise = Annotated[
    StrictInt,
    Field(ge=0, description="Non-negative integer amount in paise (1 INR = 100 paise)."),
]


class CurrencyCode(StrEnum):
    INR = "INR"


class Provenance(StrEnum):
    BOOKED = "BOOKED"
    VERIFIED_COMMITMENT = "VERIFIED_COMMITMENT"
    MODEL_ESTIMATE = "MODEL_ESTIMATE"
    HYPOTHETICAL = "HYPOTHETICAL"


class AvailabilityStatus(StrEnum):
    VERIFIED = "VERIFIED"
    BOUNDED = "BOUNDED"
    UNAVAILABLE = "UNAVAILABLE"


class ErrorCode(StrEnum):
    CONSENT_REQUIRED = "CONSENT_REQUIRED"
    CONSENT_EXPIRED = "CONSENT_EXPIRED"
    CONSENT_REVOKED = "CONSENT_REVOKED"
    SCOPE_VIOLATION = "SCOPE_VIOLATION"
    VALIDATION_FAILED = "VALIDATION_FAILED"
    STALE_REVISION = "STALE_REVISION"
    IDEMPOTENCY_CONFLICT = "IDEMPOTENCY_CONFLICT"
    AMBIGUITY_INCOMPLETE = "AMBIGUITY_INCOMPLETE"
    INPUT_UNSUPPORTED = "INPUT_UNSUPPORTED"
    NOT_FOUND = "NOT_FOUND"


class ContractModel(BaseModel):
    """Base contract model enforcing strict schema boundaries across modules."""

    model_config = ConfigDict(extra="forbid", frozen=True)


class MoneyAmount(ContractModel):
    amount_paise: Paise
    currency: CurrencyCode = CurrencyCode.INR


class TimestampQuad(ContractModel):
    """Explicit temporal semantics — never collapse these four timestamps."""

    effective_at: AwareDatetime = Field(description="When the business event occurred.")
    recorded_at: AwareDatetime = Field(description="When the source system recorded the event.")
    observed_at: AwareDatetime = Field(description="When the app/owner observed the record.")
    available_at: AwareDatetime = Field(
        description="Earliest time the system may legitimately use this record in decisions."
    )


class UnknownValue(ContractModel):
    """Explicit unknown representation so missing evidence is never silently coerced to zero."""

    status: AvailabilityStatus = AvailabilityStatus.UNAVAILABLE
    reason_code: str = Field(min_length=1)
    explanation: str = Field(min_length=1)


class ApiErrorDetail(ContractModel):
    code: ErrorCode
    message: str = Field(min_length=1)
    details: dict[str, Any] | None = None


class ErrorEnvelope(ContractModel):
    request_id: str = Field(min_length=1)
    schema_version: str = SCHEMA_VERSION
    error: ApiErrorDetail


class ApiMeta(ContractModel):
    request_id: str = Field(min_length=1)
    schema_version: str = SCHEMA_VERSION
    is_synthetic: bool = True
    synthetic_label: str = "Synthetic data"
