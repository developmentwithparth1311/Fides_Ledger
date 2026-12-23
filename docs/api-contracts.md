# VyaparSetu API Contracts (`/api/v1`)

- **Schema Version:** `1.0.0`
- **Prefix:** `/api/v1` (plus `/health` alias)
- **Headers:**
  - `X-Request-Id`: Returned on every response (propagated if provided by caller; generated otherwise).
  - `Idempotency-Key`: Required on all write (`POST`) endpoints that mutate state. Retrying the same key + payload hash returns the original response; reusing a key with a different payload returns `409 IDEMPOTENCY_CONFLICT`.

---

## 1. Standard Error Envelope

Errors never echo raw uploaded payloads, bank references, or secrets.

```json
{
  "request_id": "req_019a2b3c4d5e6f70",
  "schema_version": "1.0.0",
  "error": {
    "code": "STALE_REVISION",
    "message": "Expected revision rev_001 is no longer the latest revision for business biz_meera.",
    "details": {
      "expected_revision_id": "rev_001",
      "current_revision_id": "rev_002"
    }
  }
}
```

### Standard Error Codes

| Code | HTTP Status | Meaning |
|---|---:|---|
| `CONSENT_REQUIRED` | 403 | No active consent grant exists for this business/purpose. |
| `CONSENT_EXPIRED` | 403 | Consent grant has passed `expires_at`. |
| `CONSENT_REVOKED` | 403 | Consent was revoked; derived outputs are invalidated. |
| `SCOPE_VIOLATION` | 403 | Requested data type or date range is outside the active consent grant. |
| `VALIDATION_FAILED` | 422 | Input payload or ledger file failed schema/invariant validation. |
| `STALE_REVISION` | 409 | Guarded write targeted an outdated `expected_revision_id`. |
| `IDEMPOTENCY_CONFLICT` | 409 | Same `Idempotency-Key` reused with a different request payload hash. |
| `AMBIGUITY_INCOMPLETE` | 200 | Hard search cap reached; response returns `status=INCOMPLETE` with `cap_hit` metadata (never a partial verdict). |
| `INPUT_UNSUPPORTED` | 400 | Unsupported file type, size (>10 MB), or unsupported scenario parameter. |
| `NOT_FOUND` | 404 | Requested resource does not exist. |

---

## 2. Endpoint Summary

| Method & Path | Purpose | Mutates State? |
|---|---|---|
| `GET /health`, `GET /api/v1/health` | Service & SQLite diagnostics | No |
| `POST /api/v1/consents` | Create simulated consent grant | Yes (`Idempotency-Key`) |
| `POST /api/v1/consents/{id}/revoke` | Revoke consent & invalidate derived outputs | Yes (`Idempotency-Key`) |
| `POST /api/v1/businesses/{id}/imports/preview` | Parse & validate CSV/JSON in memory | No |
| `POST /api/v1/businesses/{id}/imports` | Commit validated import to immutable `LedgerRevision` | Yes (`Idempotency-Key`) |
| `GET /api/v1/businesses/{id}/workspace` | Safe workspace summary & latest revision | No |
| `GET /api/v1/businesses/{id}/assessments/latest` | Health tiles, separate confidence card, findings, warnings | No |
| `GET /api/v1/findings/{id}` | Finding detail & referenced source rows | No |
| `GET /api/v1/businesses/{id}/forecast` | Base & stress cash forecast + warnings | No |
| `GET /api/v1/businesses/{id}/revenue-forecast` | F11 weekly accrued-sales baseline & 80% band | No |
| `GET /api/v1/businesses/{id}/working-capital` | F13 AR + inventory − AP with bounds/unknowns | No |
| `GET /api/v1/businesses/{id}/readiness` | F16 versioned policy readiness checklist | No |
| `GET /api/v1/businesses/{id}/stress-indicators` | F18 rule-based stress indicators (not PD) | No |
| `POST /api/v1/businesses/{id}/affordability` | F17 hypothetical base/stress affordability corridor | No |
| `GET /api/v1/businesses/{id}/payment-timing` | Optional F12 payment-timing predictions/metadata | No |
| `POST /api/v1/businesses/{id}/ambiguity-tests` | F8/F9 candidate states, guard-time sets, robust verdicts (accepts request-scoped hypothetical overrides) | No |
| `POST /api/v1/businesses/{id}/evidence-confirmations` | Confirm receipt application against `expected_revision_id` (creates child revision) | Yes (`Idempotency-Key`) |
| `GET /api/v1/businesses/{id}/actions` | F10 rule-generated action plan | No |
| `GET /api/v1/businesses/{id}/meta/assumptions` | Policy versions, operational limits, non-goals | No |

---

## 3. Validated Example Payloads

All canonical JSON examples live in `backend/tests/fixtures/contracts/` and are validated against the Pydantic models in CI (`backend/tests/unit/test_contracts.py`):

- `consent_grant.json` — `ConsentResponse`
- `hero_receipt_and_evidence.json` — `Receipt` + `Evidence` showing 4 distinct timezone-aware timestamps and `cash_movement_id`
- `ambiguity_test_response.json` — `AmbiguityTestResponse` for the Meera hero scenario (`S1`/`S2`, `Wait` vs `Extend`, Day-8 evidence after Day-4 guard)
- `error_stale_revision.json` — `ErrorEnvelope` (`STALE_REVISION`)
