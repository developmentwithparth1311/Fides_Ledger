import json
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError

from vyaparsetu.api.errors import VyaparSetuError, register_error_handlers
from vyaparsetu.main import create_app
from vyaparsetu.schemas import (
    SCHEMA_VERSION,
    AmbiguityTestResponse,
    ConsentResponse,
    ErrorCode,
    ErrorEnvelope,
    Evidence,
    Invoice,
    Receipt,
)

FIXTURES_DIR = Path(__file__).resolve().parents[1] / "fixtures" / "contracts"


def _load_fixture(name: str) -> dict[str, object]:
    return json.loads((FIXTURES_DIR / name).read_text(encoding="utf-8"))  # type: ignore[no-any-return]


def test_openapi_schema_generates_cleanly() -> None:
    app = create_app()
    schema = app.openapi()
    assert schema["info"]["title"] == "VyaparSetu API"
    assert "/health" in schema["paths"]
    assert "/api/v1/health" in schema["paths"]


def test_canonical_json_fixtures_validate() -> None:
    consent = ConsentResponse.model_validate(_load_fixture("consent_grant.json"))
    assert consent.meta.schema_version == SCHEMA_VERSION
    assert consent.consent.simulated is True

    hero = _load_fixture("hero_receipt_and_evidence.json")
    receipt = Receipt.model_validate(hero["receipt"])
    evidence = Evidence.model_validate(hero["exclusion_evidence"])
    assert receipt.cash_movement_id == "CM-T-77"
    assert receipt.amount_paise == 5_000_000
    timestamps = {
        receipt.effective_at,
        receipt.recorded_at,
        receipt.observed_at,
        receipt.available_at,
    }
    assert len(timestamps) == 4
    assert evidence.id == "EV-REMIT-TYPE-77"

    err = ErrorEnvelope.model_validate(_load_fixture("error_stale_revision.json"))
    assert err.error.code == ErrorCode.STALE_REVISION

    ambiguity = AmbiguityTestResponse.model_validate(_load_fixture("ambiguity_test_response.json"))
    assert [s.state_id for s in ambiguity.states] == ["S1", "S2"]
    assert ambiguity.recommended_option_id == "OPT-EXTEND"


def test_rejects_naive_timestamps() -> None:
    hero = _load_fixture("hero_receipt_and_evidence.json")
    bad_receipt = dict(hero["receipt"])  # type: ignore[arg-type]
    bad_receipt["available_at"] = "2026-12-01T18:05:00"  # missing timezone offset
    with pytest.raises(ValidationError):
        Receipt.model_validate(bad_receipt)


def test_rejects_float_money_and_missing_cash_movement_id() -> None:
    hero = _load_fixture("hero_receipt_and_evidence.json")
    float_receipt = dict(hero["receipt"])  # type: ignore[arg-type]
    float_receipt["amount_paise"] = 50000.0
    with pytest.raises(ValidationError):
        Receipt.model_validate(float_receipt)

    no_cm = dict(hero["receipt"])  # type: ignore[arg-type]
    no_cm["cash_movement_id"] = ""
    with pytest.raises(ValidationError):
        Receipt.model_validate(no_cm)


def test_rejects_inconsistent_invoice_and_unknown_extra_fields() -> None:
    with pytest.raises(ValidationError):
        Invoice.model_validate(
            {
                "id": "INV-BAD",
                "business_id": "biz_meera",
                "buyer_token": "BUYER-1",
                "issue_date": "2026-11-15",
                "due_date": "2026-11-10",
                "gross_paise": 5_000_000,
                "net_paise": 4_000_000,
                "tax_paise": 1_000_000,
            }
        )

    with pytest.raises(ValidationError):
        Invoice.model_validate(
            {
                "id": "INV-BAD-SUM",
                "business_id": "biz_meera",
                "buyer_token": "BUYER-1",
                "issue_date": "2026-11-01",
                "due_date": "2026-11-15",
                "gross_paise": 5_000_000,
                "net_paise": 4_000_000,
                "tax_paise": 900_000,
            }
        )

    with pytest.raises(ValidationError):
        Invoice.model_validate(
            {
                "id": "INV-EXTRA",
                "business_id": "biz_meera",
                "buyer_token": "BUYER-1",
                "issue_date": "2026-11-01",
                "due_date": "2026-11-15",
                "gross_paise": 5_000_000,
                "net_paise": 4_000_000,
                "tax_paise": 1_000_000,
                "unexpected_field": True,
            }
        )


def test_error_handler_maps_domain_error_to_envelope() -> None:
    app = FastAPI()
    register_error_handlers(app)

    @app.get("/boom")
    def boom() -> None:
        raise VyaparSetuError(
            ErrorCode.STALE_REVISION,
            "Expected revision rev_001 is stale.",
            details={"expected_revision_id": "rev_001"},
        )

    client = TestClient(app)
    resp = client.get("/boom")
    assert resp.status_code == 409
    parsed = ErrorEnvelope.model_validate(resp.json())
    assert parsed.error.code == ErrorCode.STALE_REVISION
    assert parsed.error.details == {"expected_revision_id": "rev_001"}
