# VyaparSetu Data Dictionary

- **Schema Version:** `1.0.0`
- **Source of Truth:** `backend/src/vyaparsetu/schemas/` and `frontend/src/api/types.ts`

## 1. Core Value Conventions

### Money (`*_paise`)
- All monetary values are stored and computed as **strict signed integer paise** (`1 INR = 100 paise`).
- Floating-point numbers and stringified numbers are rejected at schema validation boundaries.
- Conversion to rupees (`₹`) happens strictly at display/presentation boundaries.
- Currency defaults to `INR`.

### Temporal Semantics (Four Distinct Timestamps)
Every evidence-bearing financial record preserves four distinct timezone-aware ISO-8601 timestamps (naive timestamps without timezone offset are rejected):

| Field | Meaning |
|---|---|
| `effective_at` | When the underlying business event occurred. |
| `recorded_at` | When the source system (bank, accounting export) recorded the event. |
| `observed_at` | When VyaparSetu or the business owner observed the record. |
| `available_at` | Earliest timestamp when the system may legitimately use this evidence in decisions. Guard-time checks enforce `available_at <= latest_commit_at` (inclusive, after timezone normalization). |

### Provenance
Every figure or cash event carries an explicit `Provenance` label (separate from the UI synthetic-data banner):
- `BOOKED`: Observed historical bank or settled accounting record.
- `VERIFIED_COMMITMENT`: Documented obligation or confirmed payment commitment.
- `MODEL_ESTIMATE`: Baseline forecast or optional payment-timing estimate.
- `HYPOTHETICAL`: Stress case, user-edited scenario override, or affordability assumption.

### Unknowns
Missing records are represented via `UnknownValue` (`status: UNAVAILABLE`, `reason_code`, `explanation`) and are **never silently coerced to zero**.

---

## 2. Domain Entities

### `Invoice`
| Field | Type | Description |
|---|---|---|
| `id` | `string` | Stable invoice identifier (e.g. `INV-101`). |
| `business_id` | `string` | Owning business identifier. |
| `buyer_token` | `string` | Tokenized counterparty identifier (no PII). |
| `issue_date` | `date` | Invoice issue date. |
| `due_date` | `date` | Invoice due date (`>= issue_date`). |
| `currency` | `"INR"` | ISO currency code. |
| `gross_paise` | `int >= 0` | Total invoice amount (`net_paise + tax_paise`). |
| `net_paise` | `int >= 0` | Pre-tax invoice amount. |
| `tax_paise` | `int >= 0` | Tax amount. |
| `status_flags` | `string[]` | Optional validation/state markers. |

### `Receipt` & `BankTxn` (`cash_movement_id` Invariant)
- Every `Receipt` links via `cash_movement_id` to **exactly one** `BankTxn` (or explicit non-bank cash movement).
- The `BankTxn` affects booked cash **once**. `ReceiptApplication` records update invoice residuals only and never replay cash into the simulation.
- `Receipt.settlement_type` (`customer_invoice_payment`, `advance`, `unapplied`, `unknown`) governs whether the `UNAPPLIED_OR_ADVANCE` state is excluded when supported by explicit `Evidence`.

### `ReceiptApplication`
Links a `receipt_id` to an `invoice_id` for `amount_paise`, tagged with `verified`, optional `evidence_id`, `observed_at`, and `available_at`.

### `Evidence`
Represents supporting evidence (`id`, `kind`, `supports`, `observed_at`, `available_at`, `source_record_ids`). Guard-time filtering compares `available_at <= option.latest_commit_at`.

### `LedgerRevision`
Immutable snapshot (`id`, `business_id`, `revision_no`, `created_at`, `available_at`, `source_hashes`, `parent_revision_id`). Evidence confirmations create a new child revision rather than mutating a prior revision in place.

### Supporting P0.5 Entities
- `Payable`: Supplier bills (`id`, `supplier_token`, `issue_date`, nullable `due_date`, `amount_paise`, `paid_paise`).
- `InventorySnapshot`: Observed inventory valuation (`as_of_date`, `value_paise`, `observed_at`, `available_at`).
- `Commitment`: Recurring/documented obligations (wages, rent, EMI, supplier schedules).
- `GstMonthlySummary`: Monthly outward taxable sales (`period_ym` `YYYY-MM`, `outward_taxable_paise`, `tax_paise`).

### Decision & Cash Engine Entities
- `CashEvent`: Pure simulation input (`id`, `at`, `amount_paise`, `kind`, `provenance`, `source_record_ids`).
- `CashSimulationResult`: Pure simulation output (`opening_paise`, `cash_floor_paise`, `horizon_end`, `path`, `first_breach`, `min_balance_paise`, `ending_balance_paise`, `policy_version`, `input_version`).
- `CandidateState`: Feasible receipt allocation state (`state_id`, e.g. `S1`, `S2`, `S_UNAPPLIED`; `allocations`; `open_residuals_paise`; `exclusion_evidence_ids`).
  - **Discrete allocation policy:** Unverified receipts enumerate discrete invoice-level assignments conserving receipt and invoice residuals (never arbitrary 1-paise continuous splits unless supported by explicit partial-payment evidence).
- `InformationSet`: States indistinguishable at `guard_time` given `visible_evidence_ids` vs. `unavailable_evidence_ids`.

---

## 3. Versioning & Compatibility Policy

1. `SCHEMA_VERSION` uses Semantic Versioning (`MAJOR.MINOR.PATCH`), currently `1.0.0`.
2. Additive optional fields with defaults increment `MINOR`. Breaking field renames, removals, or enum removals increment `MAJOR` and require a coordinated PR updating `backend/src/vyaparsetu/schemas/`, `frontend/src/api/types.ts`, contract fixtures, and docs in the same PR.
3. All domain/request models use `extra="forbid"` so schema drift fails loudly in contract tests.
