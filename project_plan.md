# VyaparSetu — Final Project and Implementation Plan

> **Purpose of this document:** This is the project’s source of truth for product scope, architecture, data, implementation, GitHub issues, and coding-agent instructions. Every contributor or coding agent should read this document before changing code. GitHub issues should link to the relevant sections below. If implementation needs to depart from this plan, update the plan or record the reason in an Architecture Decision Record (ADR) in the same PR.

**Competition:** TechFiesta ’27, PICT Pune  
**Problem statement:** FT-06 — AI-Powered MSME Credit & Business Health Assessment  
**Product name:** VyaparSetu (working name; team confirms before submission)  
**Team size:** Four people; owners of issues are initially left open for team assignment  
**Primary user:** One fictional MSME owner persona, Meera Joshi  
**Data policy:** Seeded synthetic data for the complete demo; public data, if used, is limited to isolated parser/schema checks  
**Architecture direction:** Modular monolith with explicit module boundaries and API contracts  
**Plan status:** Final implementation baseline, corrected for the issues listed in Section 2. Revisit only through a documented team decision.

**Organiser expectation source:** The team supplied screenshots of the TechFiesta FT-06 page. They state the problem and expected capabilities and require an end-to-end working prototype with defined input, processing/model layer, user-facing output/investigation interface, enough test data, and documented assumptions/limitations. This plan treats those screenshots as the supplied organiser reference; verify the live page before submission if it changes.

---

## 1. Problem statement and product goal

### 1.1 Problem statement

Small and medium businesses hold useful financial information across bank statements, invoices, receipts, tax records, supplier bills, and manually maintained obligations. The owner may not know whether the information is complete, how a financial conclusion was reached, or whether an apparent bank credit has settled a particular invoice. A lender-facing rank or score does not by itself answer an immediate operating question such as whether the business can pay a supplier and still cover wages and rent.

FT-06 asks for an AI-powered MSME credit and business-health assessment solution with consent-based analysis, cash-flow analysis, revenue trend prediction, working-capital estimation, default-risk indicators, credit readiness, explainability, early warnings, and scenario analysis.

### 1.2 VyaparSetu in one sentence

**VyaparSetu is an owner-facing financial health and cash-decision copilot that shows what the records support, how complete and consistent that evidence is, and whether a near-term action works across the plausible interpretations of the records.**

### 1.3 Core demo story

The demo follows one fictional owner, Meera, through a concrete decision:

1. She sees a simulated consent screen and the data scope.
2. She loads labelled synthetic business records and sees validation results.
3. She views financial-health indicators beside a separate evidence-confidence card.
4. She opens a finding and sees the underlying invoice and receipt rows.
5. She tests an ambiguous ₹50,000 bank receipt that could have settled either of two invoices.
6. The system simulates cash under every supported receipt assignment and compares “wait” with a documented supplier extension.
7. It identifies which action works across the states, which evidence would resolve the ambiguity, and when that evidence is expected relative to the supplier deadline.
8. It gives a few actions tied to the findings.

The central differentiator is the **evidence-preserving decision flow**: keep plausible receipt assignments, trace the inputs, and test the action across the states the evidence still allows. The project does not claim a novel credit score or validated loan-default prediction.

### 1.4 Product principles

- **Evidence before conclusions:** findings link to source rows and versioned rules.
- **Unknown is not zero:** missing records do not silently become zero or make a healthy business look unhealthy.
- **Three separate views:** business health, evidence confidence, and readiness checklist are separate.
- **Preserve ambiguity:** do not label a best-ranked match as a verified fact.
- **Robust decisions:** prefer an action that preserves the cash floor in all feasible states over a fragile best-case action.
- **Provenance on every figure:** `BOOKED`, `VERIFIED_COMMITMENT`, `MODEL_ESTIMATE`, or `HYPOTHETICAL`; synthetic-data banner is separate.
- **Owner first:** a lender-readable export is optional and consent-gated.
- **No overclaiming:** pattern-for-review is not fraud detection; affordability is not loan eligibility or a guarantee.

### 1.5 Explicit non-goals for this event

- No production AA or GSTN integration. Any consent flow is clearly labelled simulated.
- No trained loan-default classifier or probability of default.
- No lender approval engine, bureau rank, or guaranteed “safe loan amount.”
- No multi-tenant production security claim. The demo is a controlled prototype; authorization assumptions must be stated.
- No independent microservices, Kubernetes, or cloud platform dependency for the core demo.
- No LLM involvement in calculations, matching, forecasts, or decisions.

### 1.6 Organiser-listed capabilities and prototype expectation

The supplied organiser screenshots show these expected FT-06 capabilities: business cash-flow analysis; revenue trend prediction; working-capital estimation; default-risk indicators; credit-readiness score; explainable assessment; early-warning indicators; and what-if scenario analysis. The screenshots also describe an end-to-end working prototype with a clearly defined input, processing/model layer, and user-facing output or investigation interface, enough test data to demonstrate claimed functionality, and documented assumptions and limitations.

The release plan therefore requires a demonstrable implementation path for **all eight capabilities**. “Required” means a visible, tested prototype capability with honest limitations; it does not mean a trained default model, a lender decision, or unsupported real-world accuracy. The readiness capability will be implemented as an explainable policy checklist with an overall status and an optional policy score only if defensible and clearly labelled. The original problem statement uses “credit-readiness score”; the product will answer that requirement without presenting its own number as a lender rank.

---

## 2. Corrections and decisions made in this final plan

These decisions resolve the earlier review findings and are binding for initial implementation.

### 2.1 The hero scenario has exactly two feasible assignment states

The hero fixture includes a **verified remittance-reference constraint** that establishes RCPT-77 is a customer settlement and not an advance or unapplied receipt. It does not identify which of INV-101 or INV-102 it settled. Therefore the only feasible allocations are:

- S1: RCPT-77 settles INV-101; INV-102 remains open.
- S2: RCPT-77 settles INV-102; INV-101 remains open.

The unapplied/advance alternative remains part of the general algorithm **unless evidence rules it out**. The fixture must contain the explicit constraint and a test that removing it introduces the unapplied state. Do not hard-code “two states” as a global rule.

### 2.2 A bank credit and a receipt are one cash movement

Every receipt has a `cash_movement_id` linking it to exactly one bank transaction (or to an explicit non-bank cash movement). The bank transaction affects booked cash once. Receipt applications affect invoice residuals only; they never add cash again. Future projections schedule only residual expected collections and future events, never a receipt already represented in bank actuals.

Import validation rejects duplicate cash representation and reports unmatched bank credits as unknown/unlinked evidence. State simulation changes invoice residuals and future expected collections; it does not replay RCPT-77 as a second inflow.

### 2.3 P0 freeze means requirements freeze, not feature-completion date

At the end of Week 3, the team freezes P0 scope and acceptance criteria. F8–F10 may finish in Week 4. Gate B checks F1–F7; Gate C checks F8–F10. New features do not enter P0 after the freeze.

### 2.4 Learned payment model is optional; capability coverage is required

F12 is stretch P1: a real, small supervised ML component, not a marketing label. It is worth building if the synthetic training/evaluation pipeline and demo schedule permit; otherwise document the fallback and limitations. The P0/P0.5 app must remain complete without it. The P0 end-to-end owner journey is protected first, followed by P0.5 coverage for revenue trend, working capital, readiness, affordability, and default-risk indicators. The hero decision uses explicit fixture estimates labelled `MODEL_ESTIMATE` (or `HYPOTHETICAL` if manually supplied) and still works if F12 is not built.

### 2.5 Decision-time evidence is represented explicitly

Evidence items have `observed_at` and `available_at` timestamps. Decision options have `latest_commit_at`. At a guard time, the ambiguity module may distinguish states only using evidence whose `available_at <= latest_commit_at` after timezone normalization. Evidence expected later cannot be used to choose an action before the deadline. Cutoff equality is inclusive.

### 2.6 Scalability stance

Use a modular monolith, not premature distributed services. Put computational caps, file limits, deterministic jobs, database transactions, and observability in the design now. Measure the current single-user demo. Document a plausible scale-out path (background jobs for expensive imports/forecasts, PostgreSQL for concurrent deployment, object storage for files) without claiming that path has been implemented or benchmarked.

### 2.7 Required capability coverage before release

F11 (revenue trend prediction), F13 (working-capital estimation), F16 (credit-readiness response), F17 (affordability corridor), and F18 (default-risk indicators) are required **P0.5 — capability coverage**. P0.5 is completed after the P0 core and before Release Gate E. F12, the learned invoice payment-timing model, remains optional. F11 must work with a naive or moving-average baseline and a clearly labelled uncertainty band; it does not require a learned model. F13, F16, and F18 are transparent rules/calculations. This aligns the build with the organiser’s expected capability list while keeping the P0 receipt-ambiguity path intact.

If time becomes constrained, reduce polish and optional P1/P2 work first. Do not silently remove a required capability from P0.5. If a capability must be reduced, retain a minimal demonstrable version, name the limitation in the UI/method page, and record the decision in an issue and release notes.

---

## 3. Functional scope and acceptance summary

### 3.1 P0 — complete, integrated demo

| ID | Feature | Required outcome |
|---|---|---|
| F1 | Simulated consent and scope | Purpose, data types, date range, expiry, visible simulated label, revocation invalidates derived outputs |
| F2 | Ledger import and validation | Preview does not write; commit creates immutable revision; validation findings are visible |
| F3 | Cash-flow analysis | Period totals tie out; transfers are not revenue; totals trace to source rows |
| F4 | Evidence-confidence card | High/Medium/Low/Not enough evidence with reasons; never blended with health |
| F5 | Business-health profile | Six indicator tiles with provenance, trend, unknown state, and explanation |
| F6 | Traceable findings | Each finding has rule ID, inputs, record IDs, amount/date and plain-language explanation |
| F7 | Cash forecast and warning | Base/stress paths, owner cash floor, first breach, event driver and provenance |
| F8 | Receipt Ambiguity Test | Enumerate feasible assignments within caps and replay each through the shared engine |
| F9 | Decision Robustness View | Action × state verdict grid; pass/fail/withheld and first failure evidence |
| F10 | Evidence-to-Action plan | 3–7 rule-generated actions tied to finding IDs, category, urgency and deadline |

### 3.2 P0.5 — required FT-06 capability coverage before release

P0.5 is a required milestone between the P0 decision demo and final release. These features have visible, testable minimum versions:

| ID | Feature | Minimum release implementation |
|---|---|---|
| F11 | Revenue trend prediction | Weekly accrued-sales baseline (last week or 4-week moving average) and an empirical/fallback band; show history, horizon, assumptions, and “few observations”/synthetic limitation |
| F13 | Working-capital estimation | AR + observed inventory − known AP; each component verified/bounded/unavailable; show a range or “cannot compute” when needed |
| F16 | Credit-readiness response | Versioned Met/Not met/Unknown policy checklist with overall Ready on this policy / Not yet / Indeterminate. Show checklist breakdown; do not imply lender scoring. Only add optional weighted score if it passes sensitivity and claims review |
| F18 | Default-risk indicators | Rule-based stress indicators from the business’s own records, with Normal/Watch/High, evidence links, and explicit “not a probability of default” label |
| F17 | Credit affordability corridor | Hypothetical principal/rate/tenor converted to repayment events; show stress/base maximum under the cash floor, assumptions and first failure; never call it a safe amount or loan offer |

These requirements cover the organiser’s named revenue, working-capital, default-risk, and credit-readiness capabilities and add a practical credit-affordability view without requiring machine learning. Their work can start against fixtures alongside P0 modules, but release integration follows the stable ledger, assessment, and cash contracts.

### 3.3 P1 — after P0.5, if capacity permits

F12 learned invoice payment-timing model (stretch); F14 GST/invoice/bank consistency and F19 printable lender evidence page are the first optional priorities after P0.5; F15 integrity patterns follow. F17 affordability corridor moves into required P0.5. Optional work must not jeopardize required integration or rehearsal.

### 3.4 P2 — roadmap unless P0.5 and release gates are secure

F20 Hindi/Marathi localization, F21 invoice-financing value under ambiguity, F22 smallest buyer-delay witness, F23 AA sandbox connector, F24 grounded LLM paraphrase (off by default), F25 historical replay. These are not part of the core issue critical path.

---

## 4. System architecture

### 4.1 Architecture style

Build a **modular monolith**: one FastAPI application, one React application, one relational database file for local demo, and modules with explicit imports and contracts. Module boundaries should allow future extraction but no module should require a network call to another module in the initial version.

### 4.2 Logical component diagram

```text
React web app
  ├── Consent and data scope
  ├── Import and validation
  ├── Overview: health + confidence + warnings
  ├── Findings drawer
  ├── Decision: ambiguity states + robustness grid
  └── Action plan / method and limits
             │ typed HTTP JSON API
FastAPI application
  ├── API layer: validation, auth/demo context, error mapping
  ├── Consent service ───────────────┐
  ├── Ledger service                  │ scope checks
  ├── Assessment service              │
  ├── Findings/action service          │
  ├── Decision service                 │
  │     └── Pure cash engine           │
  ├── Repository/unit-of-work layer    │
  └── Audit/diagnostics                │
             │                         │
SQLAlchemy repositories / SQLite      │
  ├── immutable ledger revisions      │
  ├── source rows and links           │
  ├── consent and audit events        │
  └── derived assessment snapshots    │
             ▲
Seeded synthetic dataset + manifest ──┘
```

### 4.3 Module responsibilities and dependency direction

```text
shared schemas/config/errors
        ↑        ↑         ↑
ledger     cash_engine   consent
   ↑            ↑           ↑
assessment   decisions      API
       \         |          /
            API composition
                  ↑
              frontend client
```

Rules:

1. `cash_engine` is a pure library: no database, filesystem, HTTP, or random calls.
2. `decisions` calls `cash_engine`; it does not implement a second balance simulator.
3. `ledger` owns normalization, validation, revisions and record relationships.
4. `assessment` and `decisions` consume repository/service interfaces and return typed results.
5. API routes orchestrate modules and enforce consent/revision guards; business rules do not live in React components.
6. Frontend uses generated or hand-maintained TypeScript contracts that match Pydantic/OpenAPI schemas. Contract changes require coordinated PR review.
7. Shared schemas remain small and domain-oriented. Do not import another module’s persistence models across boundaries.

### 4.4 Proposed repository tree

```text
vyaparsetu/
  README.md
  project_plan.md
  THIRD_PARTY.md
  .gitignore
  .env.example
  docker-compose.yml
  backend/
    pyproject.toml
    uv.lock
    alembic.ini
    migrations/
    src/vyaparsetu/
      main.py
      api/{routes,dependencies,errors}.py
      core/{config,clock,ids,logging}.py
      schemas/{common,ledger,consent,assessment,decision}.py
      consent/{service,repository}.py
      ledger/{parser,validator,service,repository}.py
      cash_engine/{models,simulate}.py
      decisions/{candidates,enumeration,service}.py
      assessment/{health,confidence,forecast,service}.py
      findings/{rules,actions,service}.py
      persistence/{database,models,unit_of_work}.py
      data/{generator,fixtures}.py
    tests/{unit,property,api,fixtures}/
  frontend/
    package.json
    package-lock.json
    src/
      app/
      api/{client,types,mocks}.ts
      components/{badges,states,charts}/
      features/{consent,import,overview,findings,decision,actions,method}/
  docs/
    adr/
    api-contracts.md
    data-dictionary.md
```

This tree is a target, not a reason to create empty folders without code. Keep module files close to their owners’ code and avoid giant all-in-one files.

### 4.5 Data flow

1. Consent service creates an active grant with allowed purpose, data types, date range, expiry and simulated flag.
2. Import preview parses files in memory, enforces size/type/scope limits, normalizes timestamps and returns row-level validation results. No ledger write occurs.
3. Import commit requires an active consent grant and optional idempotency key. It atomically creates a new immutable `LedgerRevision` with source hashes and availability time.
4. Assessment reads one immutable revision and produces derived output tagged with `revision_id` and calculation/policy versions.
5. Decision service selects a receipt, generates candidates and feasible allocations, filters decision-time evidence, and calls the pure cash engine for every supported state/action combination.
6. Evidence confirmation is a guarded write against an expected revision. A moved revision returns `409 stale_revision`.
7. Revocation invalidates derived outputs and blocks subsequent reads/exports. The audit event records the revocation but not raw financial rows.

### 4.6 Scalability, reliability, and performance requirements

Initial demo targets (record actual test hardware in results):

- Single-owner local demo; at most 5,000 imported rows per file and 20,000 rows per business revision for the initial build.
- Upload body cap 10 MB; CSV/JSON only; strict field/row limits; reject malformed/oversized content with clear errors.
- Ambiguity engine hard caps: max 4 candidate invoices, max 64 feasible states, max 3 actions, max 56-day horizon. Cap hit returns `INCOMPLETE`; never silently truncate.
- Deterministic pure simulation with no internal randomness or database access.
- Import preview and commit are bounded and do not hold a transaction while parsing large input. Validate first, then short atomic commit.
- P0 API response target: p95 below 2 seconds on the fixed synthetic demo fixture, excluding cold startup. Treat as a local target, not production SLA.
- CI validates deterministic outputs and tests same-revision concurrent write behavior.

Future path, not implemented claim: move expensive forecast/model jobs to a worker queue; use PostgreSQL and connection pooling for concurrent users; use object storage for large originals; add API authentication, tenant isolation and rate limiting; add cache keyed by immutable revision and policy version. Do not add these until measured need exists.

### 4.7 Data consistency and concurrency

- Ledger revisions are immutable; an assessment references exactly one revision.
- Receipt application updates use an expected revision and transaction. Concurrent stale updates fail instead of silently overwriting.
- Write endpoints accept an idempotency key and request hash. A retry with same key/hash returns original response; same key with different payload returns conflict.
- Every persistent mutation records an `AuditEvent`.
- Preview endpoints do not write to ledger, create an assessment, or alter idempotency state.
- SQLite uses foreign keys and transaction boundaries. No assumption of multi-host SQLite writes.

### 4.8 Security and privacy boundaries

- This is a simulated single-user competition prototype. The UI must state simulation; do not represent it as production consent or legal compliance.
- No PII or real ledger rows committed. T2 public datasets remain outside repository unless terms and team policy allow a schema-only synthetic derivative.
- Do not log bank references, invoice-level sensitive text, uploaded content, tokens/secrets, or full request bodies.
- Use random opaque demo IDs; do not treat an opaque ID as authentication.
- Validate file type, encoding, row count, numeric ranges, and date ranges. Never execute uploaded content.
- Environment secrets are never committed. No secret is needed for core offline demo.

---

## 5. Technology stack and version policy

Versions below were checked on **23 December 2026**. Runtime versions are pinned exactly. Libraries are exact-pinned in lockfiles after compatibility verification; do not use floating `latest` installs in CI. If a package update is needed, update lockfile and run all tests in a dedicated PR.

### 5.1 Backend

| Technology | Version / policy | Reason |
|---|---|---|
| Python | **3.14.3** | Current stable maintenance release selected for the backend runtime |
| FastAPI | **0.168.4** | Typed HTTP API and generated OpenAPI schema |
| Pydantic | **2.14.4** | Request/response validation and domain DTOs |
| SQLAlchemy | **2.1.10** | Relational persistence and explicit transactions |
| SQLite | Runtime bundled SQLite; record version in diagnostics | Simple portable offline demo database |
| Alembic | **1.18.x**, exact lockfile patch | Schema migrations; verify compatibility with SQLAlchemy 2.1 before pin |
| Uvicorn | **0.40.x**, exact lockfile patch | ASGI server for local/demo run |
| pytest | **9.2.0** | Unit, fixture, API and property-style checks |
| Hypothesis | Exact stable version in `uv.lock` | Property tests for conservation and deterministic event ordering |
| Ruff | Exact stable version in `uv.lock` | Formatting and linting |
| HTTPX | Exact compatible version in `uv.lock` | FastAPI test client transport |

Use `uv` for environment and lock management. Commit `pyproject.toml` and `uv.lock`. Dependencies should be grouped into runtime, test, and optional forecasting groups so the P0 app does not depend on the model stack.

### 5.2 Frontend

| Technology | Version / policy | Reason |
|---|---|---|
| Node.js | **26.13.0 LTS** | Active LTS runtime for consistent installs |
| npm | Version bundled with chosen Node runtime; lock with `package-lock.json` | Reproducible dependency tree |
| React | **19.3.1** | Component UI |
| TypeScript | **5.9.x**, exact lockfile patch | Static contracts and safer API integration |
| Vite | **8.4.5** | Dev server and production bundling |
| React Router | **7.x**, exact lockfile patch | Small route-based app navigation if needed |
| Vitest | **4.x**, exact lockfile patch | UI/unit tests |
| Playwright | **1.x**, exact lockfile patch | P0 browser smoke path |
| Chart library | **Recharts 3.x** (confirm accessibility and bundle size in scaffold issue) | Cash and interval visuals; use one library only |

Pin Node using `.nvmrc` or `.node-version`; commit `package-lock.json`. Avoid adding a state-management library until state needs justify it. Prefer built-in React state and a small typed API client.

### 5.3 Modelling stack (F12 is stretch P1; baseline forecasts are required)

| Library | Version / policy | Usage |
|---|---|---|
| NumPy | **2.5.5** | Numerical arrays only where needed |
| pandas | **3.1.2** | Data preparation/evaluation; keep outside core engine |
| scikit-learn | **1.10.0** | F12 logistic payment-timing hazard model and evaluation metrics |
| statsmodels | **0.15.0** if needed | ETS/seasonal baseline; optional dependency |

Do not import pandas, sklearn, or statsmodels from `cash_engine`. Forecasting can be absent and the P0 hero scenario still works from explicit fixture estimates.

### 5.4 Delivery and quality tooling

- Docker Compose for optional reproducible local startup; core demo also gets a one-command offline run script.
- GitHub Actions: backend lint/type-check/test; frontend lint/type-check/test/build; dependency audit where reliable; no secret-bearing environments.
- OpenAPI is generated from FastAPI. Keep example payloads in docs/fixtures and test them against schemas.
- Accessibility: keyboard navigation, visible focus, contrast, labels; add axe checks if integration is straightforward.
- Licenses and attribution in `THIRD_PARTY.md` and presentation.

### 5.5 Version sources

- Python 3.14.3: [Python version documentation](https://www.python.org/doc/versions/).
- Node 26 LTS: [Node.js release schedule](https://github.com/nodejs/Release).
- React 19.3.1: [npm React package](https://www.npmjs.com/package/react).
- FastAPI 0.168.4: [PyPI FastAPI](https://pypi.org/project/fastapi/).
- Pydantic 2.14.4: [PyPI Pydantic](https://pypi.org/project/pydantic/).
- SQLAlchemy 2.1.10: [PyPI SQLAlchemy](https://pypi.org/project/SQLAlchemy/).
- Vite 8.4.5: [npm Vite package](https://www.npmjs.com/package/vite).
- NumPy 2.5.5, pandas 3.1.2, scikit-learn 1.10.0: their package pages on [PyPI](https://pypi.org/).

These are checked versions, not a promise that every transitive combination is compatible. Issue #1 must prove the full lockfile resolves and CI runs before module work fans out.

---

## 6. Data strategy and data specification

### 6.1 Data tiers

| Tier | Source | Use | Restrictions |
|---|---|---|---|
| T1 default | Team-generated seeded synthetic records | Entire demo, tests, pipeline checks | Label every screen/output “Synthetic data”; no real-world accuracy claim |
| T2 optional | Public datasets (Mendeley invoice corpus, Nashville vendor payments, Barnet late-payments) | Parser and schema tests only; isolated records | Check terms; foreign/government or selected-late bias; never join sources into a fake business; never feed cash engine |
| T3 optional | Consented, redacted friendly business exports | Private realism check only | Written permission, tokenized, private directory, never committed or shown without separate permission |

T1 is sufficient. T2 and T3 are not dependencies for demo completion.

### 6.2 Seeded synthetic generator

Generator inputs: `seed`, `persona`, `start_date`, `weeks`, `buyer_count`, `supplier_count`, `weekly_sales`, `seasonality_profile`, `buyer_delay_profiles`, and `issue_flags`.

Generator output per business: CSV or equivalent typed fixtures plus manifest and `ground_truth.json` containing expected planted issues. Files: invoices, receipts, receipt applications, bank transactions, bank balances, inventory, payables, commitments, decision options, GST monthly summaries, consent and manifest.

Generator invariants:

- All money is signed integer paise and currency is INR.
- Opening balance + signed bank transactions = closing balance for each account/period.
- Receipt application totals cannot exceed receipt amount; invoice applied totals cannot exceed gross amount.
- Each receipt’s cash movement is represented once via `cash_movement_id`.
- Invoice due date is issue date plus explicit terms.
- Bank receipt amount/date corresponds to receipt with declared posting lag.
- GST outward total broadly agrees with invoice net sales except declared planted differences.
- Buyer payment delays include prompt, slow, late and partial-paying cases.
- Same seed and generator version produce byte-stable source fixtures, excluding generated-at metadata.

Personas: Clean, Seasonal, Stressed, Manipulated, Thin-file. Hero Meera is a fixed, hand-authored scenario with Stressed-lite context; it is not randomized.

### 6.3 Corrected hero receipt constraints

Receipt RCPT-77 is ₹50,000, linked to bank transaction T-77 as its one cash movement, and has `settlement_type=customer_invoice_payment`. An authenticated simulated remittance channel / reference establishes that it is an invoice settlement and rules out advance/unapplied use. The reference is intentionally insufficient to distinguish INV-101 and INV-102. Candidate evidence makes both compatible. Thus exactly S1 and S2 exist. A negative fixture removing the settlement-type evidence must produce a third `UNAPPLIED_OR_ADVANCE` state.

This evidence design is a simulation fixture, not a claim of real authentication. UI text describes the reference as a verified simulated constraint.

### 6.4 Key schemas

```text
Invoice(id, business_id, buyer_token, issue_date, due_date, currency,
        gross_paise, net_paise, tax_paise, status_flags)
Receipt(id, business_id, effective_at, recorded_at, amount_paise, currency,
        cash_movement_id, settlement_type, source, observed_at, available_at)
ReceiptApplication(id, receipt_id, invoice_id, amount_paise, verified,
                   evidence_id, observed_at, available_at)
BankTxn(id, account_token, ts, posting_date, direction, amount_paise,
        booked, cash_movement_id, masked_ref, source_hash)
Evidence(id, kind, supports, observed_at, available_at, source_record_ids)
LedgerRevision(id, business_id, revision_no, created_at, available_at,
               source_hashes, parent_revision_id)
DecisionOption(id, kind, capacity_paise, fee_rule, latest_commit_at,
               events, documented, evidence_id)
CashEvent(id, at, amount_paise, kind, provenance, source_record_ids)
```

`effective_at` describes when a business event occurred; `recorded_at` when the source recorded it; `observed_at` when the app/owner observed it; `available_at` when the system could legitimately use it. Do not collapse these timestamps.

### 6.5 Validation issue IDs

Keep plan IDs and automate detection where in scope: PI-01 exact duplicate bank row; PI-02 conflicting invoice duplicate; PI-03 currency mismatch; PI-04 failed bank tie-out; PI-05 over-applied receipt; PI-06 ambiguous matching; PI-07 unlinked credit; PI-08 missing bank month; PI-09 transfer excluded from revenue; PI-10 circular flow; PI-11 cash deposit pattern; PI-12 window-dressing pattern; PI-13 GST bridge variance; PI-14 overdue partial payment; PI-15 payable without due date; PI-16 evidence arrives after guard; PI-17 revocation; PI-18 timezone normalization; PI-19 same-time event ordering; PI-20 cutoff equality.

### 6.6 Real data route for future feasibility

Potential bank data path: AA via an appropriately regulated partner, or local statement upload. GST data requires a permitted route/partner. Invoices, receipts, inventory and payables can originate from accounting exports or owner entry. The prototype uses synthetic substitutes. A future partner route is a roadmap, not an implemented integration or legal claim.

---

## 7. Cash engine and decision algorithm

### 7.1 Cash engine contract

Pure function:

```python
simulate(
    opening_paise: int,
    events: Sequence[CashEvent],
    cash_floor_paise: int,
    horizon_end: datetime,
) -> CashSimulationResult
```

Result includes ordered path, first event below floor (nullable), minimum balance, ending balance, event provenance, and input/policy version. No random behavior, persistence access, or side effects.

Rules:

1. Use integer paise internally. Convert to rupees only at API/UI boundary.
2. Normalize timezone before comparisons; preserve original offset in source metadata.
3. Sort by timestamp, then inflows before outflows, then stable event ID.
4. Test balance after every event, not just day-end.
5. Include all costs, repayments and commitments in horizon.
6. Historical bank cash movement counted exactly once. Invoice allocation changes residuals, not cash.
7. Future collection events may only represent residual invoice amounts not already reflected in bank actuals.
8. Each event has provenance and source references.
9. Cutoff equality is inclusive.

### 7.2 Candidate generation and feasible state enumeration

Inputs: immutable ledger revision, selected receipt, evidence available at each relevant time, cash floor, horizon, options, and optional stress inputs.

1. Anchor only allocations backed by explicit verified applications or deterministic exact evidence according to documented rule.
2. Candidate invoice must match currency, be issued by receipt date, have positive residual, and pass counterparty/reference compatibility when present.
3. Candidate residual combinations must conserve receipt and invoice amounts. Tolerance defaults to zero paise.
4. Add unapplied/advance state unless evidence explicitly excludes it. Exclusion evidence must be returned in explanation/trace.
5. Enumerate coherent assignments jointly, enforcing cross-candidate receipt/invoice capacity. Do not independently create impossible combinations.
6. Cap 4 candidates, 64 states, 3 options, 56 days. Exceeding any cap returns `status=INCOMPLETE` with cap, count/bound and next step; no complete verdict from partial enumeration.
7. For each state, calculate residuals. Schedule only future collections for open residuals. Use documented promise, then selected payment-timing estimate, then due-date/buyer-history fallback; each future event is `MODEL_ESTIMATE` or `VERIFIED_COMMITMENT` as appropriate.
8. Run shared cash engine for every state/action/stress variant.

### 7.3 Guard-time information sets and verdicts

For each decision option, use its `latest_commit_at`. Evidence with `available_at` after this cutoff cannot distinguish states. Group states into information sets by evidence visible at the cutoff. An action is robust only if it preserves the floor in every state in every information set applicable before the action deadline.

Verdicts:

- `WORKS_IN_ALL`: all supported states/required stress variants stay at/above floor.
- `FAILS_IN_SOME`: at least one supported state has a first breach; return the first breach path and state.
- `WITHHELD`: missing or unsupported fee/deadline/required input prevents a responsible result.
- `INCOMPLETE`: enumeration cap reached; no winner is selected from incomplete search.

Default selection: among `WORKS_IN_ALL` options choose the lowest worst-case fee. If none work, state that no option is robust. Expected-fee display may be added only when owner probabilities are explicitly supplied and labelled; it never overrides the floor check.

### 7.4 Reference hero fixture

Day 0 opening cash ₹90,000; floor ₹40,000. Wages −₹8,000 on days 3, 10, 17; regular modelled receipts +₹20,000 days 5, 12, 19; supplier bill −₹55,000 day 6 under Wait; rent −₹15,000 day 10; EMI −₹12,000 day 15. Extend option pays supplier day 21 with ₹1,100 fee, must be accepted by day 4. RCPT-77 already occurred and is part of opening/current booked cash; never add it again. S1 leaves INV-102 expected day 20. S2 leaves INV-101 expected day 8. Stress S2 delays that future collection to day 15.

Expected results:

| Case | Wait first breach / min | Extend first breach / min / ending |
|---|---|---|
| S1 | Day 10 after wages ₹39,000; min ₹24,000 | None; min ₹79,000; ending ₹92,900 |
| S2 | None; min ₹47,000 | None; min ₹82,000; ending ₹92,900 |
| S2 delayed to day 15 (hypothetical) | Day 10 ₹39,000; min ₹24,000 | None; min ₹79,000; ending ₹92,900 |

Required verdict: Extend works in every supported state and stress case, worst-case fee ₹1,100. Wait fails in S1 and delayed S2. Remittance evidence expected day 8 is after day-4 guard, so it cannot inform the original decision. The UI may recommend asking for evidence now, but the recommendation must not imply the evidence will arrive in time.

---

## 8. API contract outline

Prefix `/api/v1`. JSON responses include `request_id`; errors have stable `code`, plain `message`, optional `details`, and no sensitive payload echo.

| Method/path | Purpose | Write? |
|---|---|---|
| `POST /consents` | Create simulated consent | Yes, idempotent |
| `POST /consents/{id}/revoke` | Revoke and invalidate derived artifacts | Yes, idempotent |
| `POST /businesses/{id}/imports/preview` | Parse and validate without mutation | No |
| `POST /businesses/{id}/imports` | Commit import to immutable revision | Yes, idempotent |
| `GET /businesses/{id}/workspace` | Revision and safe summary | No |
| `GET /businesses/{id}/assessments/latest` | Health, confidence, findings, warnings | No |
| `GET /findings/{id}` | Finding and referenced source rows | No |
| `GET /businesses/{id}/forecast` | Cash forecast and warning details | No |
| `GET /businesses/{id}/revenue-forecast` | F11 weekly accrued-sales baseline/forecast, band, method and limits | No |
| `GET /businesses/{id}/working-capital` | F13 components, bounds and unavailable reasons | No |
| `GET /businesses/{id}/readiness` | F16 checklist statuses, overall status and policy version | No |
| `GET /businesses/{id}/stress-indicators` | F18 rule indicators, evidence and thresholds | No |
| `POST /businesses/{id}/affordability` | F17 hypothetical assumptions and base/stress corridor | No ledger mutation |
| `GET /businesses/{id}/payment-timing` | Optional F12 predictions/method metadata for open invoices | No |
| `POST /businesses/{id}/ambiguity-tests` | Candidate states and robust action result; accepts optional scenario overrides | No ledger mutation |
| `POST /businesses/{id}/evidence-confirmations` | Confirm receipt application against revision | Yes, idempotent |
| `GET /businesses/{id}/actions` | Action plan | No |
| `GET /businesses/{id}/meta/assumptions` | Policy, versions, limits | No |

Standard codes: `CONSENT_REQUIRED`, `CONSENT_EXPIRED`, `CONSENT_REVOKED`, `SCOPE_VIOLATION`, `VALIDATION_FAILED`, `STALE_REVISION`, `IDEMPOTENCY_CONFLICT`, `AMBIGUITY_INCOMPLETE`, `INPUT_UNSUPPORTED`, `NOT_FOUND`.

All API examples in `docs/api-contracts.md` must validate against schemas. API writes require `Idempotency-Key`; import commit additionally includes `expected_revision` where applicable. No write endpoint accepts an unbounded array or arbitrary file size.

---

## 9. Detailed implementation plan and GitHub issue backlog

### 9.1 Ownership model

The team has four people. **All issue assignees remain unassigned until the team mutually assigns them.** The “suggested capability area” column helps the team plan but is not an assignment. Each issue should have one DRI after the team decides and one reviewer who did not author the implementation.

### 9.2 Milestone M0 — architecture and foundation

#### Issue #1 — Architecture decisions, repository scaffold, and CI

**Type:** Architecture / Foundation  
**Dependencies:** None  
**Goal:** Establish a runnable baseline and record architecture decisions before parallel implementation.

**Tasks:**

- Create frontend/backend workspace and target tree from Section 4.4.
- Add this plan and `docs/adr/0001-modular-monolith.md` documenting module boundaries, local demo assumptions, performance targets, and future scale path.
- Pin Python and Node runtimes and resolve exact dependency lockfiles. Use supported compatible versions; run dependency-resolution checks before merge.
- Add backend FastAPI health endpoint, frontend shell, root README, `.env.example`, `.gitignore`, `THIRD_PARTY.md`.
- Add CI jobs for Python lint/type-check/tests and frontend lint/type-check/test/build.
- Add local startup and offline reset instructions.

**Acceptance:** clean checkout can install from lockfiles, start backend and frontend, hit health endpoint, and pass empty baseline CI. No credentials or data required.

#### Issue #2 — Shared domain schemas, data dictionary, API and error contracts

**Type:** Architecture / Contracts  
**Dependencies:** #1  
**Goal:** Make parallel modules implement compatible data structures.

**Tasks:** define Pydantic and matching TypeScript contracts for money, provenance, timestamps, unknowns, consent, ledger records, revision, evidence, findings, cash events/results, decision state, action, and error. Define `cash_movement_id`, timestamp meanings, state identifiers, stable API examples and fixture serialization. Define compatibility/versioning rule.

**Acceptance:** OpenAPI schema generated; JSON examples validate; docs explain each field; contract tests fail on incompatible fixture. Contracts explicitly distinguish `effective_at`, `recorded_at`, `observed_at`, and `available_at`.

#### Issue #3 — Policy configuration and claims/wording baseline

**Type:** Product / Architecture  
**Dependencies:** #2  
**Goal:** Put thresholds and wording outside code and prevent prohibited claims.

**Tasks:** initial versioned `health_v1`, `warnings_v1`, `actions_v1`; provenance labels; approved and forbidden wording list; claims linter for UI strings/docs where feasible. Readiness policy is required P0.5 under Issue #20.

**Acceptance:** threshold values have units and version; generated output records policy version; linter catches selected forbidden phrases and supports narrow explicit allowlist.

### 9.3 Milestone M1 — parallel P0 modules (can begin once #2 contracts land)

#### Issue #4 — Seeded synthetic generator and fixed Meera hero fixture

**Suggested capability:** Data  
**Dependencies:** #2  
**Goal:** Deterministic data that exercises core flows and makes the state-count correction testable.

**Tasks:** implement Clean, Thin-file and hero fixture first; then optional personas. Include manifest, generator version, seed, source fixture, ground truth. Implement cash-movement linkage. Include settlement-type evidence that excludes unapplied state while preserving two invoice states, and a second fixture without that evidence that produces the unapplied state. Ensure simulated record data and expected engine amounts match Section 7.4.

**Acceptance:** same seed/version stable; cash and invoice conservation checks pass; no double-counted bank credit; hero yields exactly two states only with exclusion evidence; removing evidence yields third state. Include examples for frontend mocks.

#### Issue #5 — Ledger parser, validation, preview, and immutable revision service

**Suggested capability:** Ledger / Backend  
**Dependencies:** #2, #4 (can start parser with small hand-authored fixture before #4 merges)  
**Goal:** Safe and deterministic data ingestion.

**Tasks:** parse supported CSV/JSON schemas; normalize timestamps; enforce size/row/date/currency constraints; validate duplicate IDs, balance tie-outs, conservation, consent scope, transfers; produce row-level preview report without writes; commit atomically as immutable revision; source hashes and idempotency.

**Acceptance:** preview causes zero persistent mutation; identical committed retry returns prior result; conflicting ID rejects revision; same receipt/bank movement counted once; revisions immutable; stale expected revision returns stable error.

#### Issue #6 — Pure deterministic cash engine

**Suggested capability:** Engine  
**Dependencies:** #2, #4 fixture (can start from Section 7.4 hand fixture)  
**Goal:** One source of truth for cash paths and breach events.

**Tasks:** implement `simulate`; exact money/time/order rules; return path, breach, min and ending balances, provenance/source IDs. Add property tests for determinism and same-time stable order.

**Acceptance:** exact Section 7.4 fixture outputs; fails at first event below floor; transaction transfer handling is upstream and clearly documented; no framework/db imports.

#### Issue #7 — Health profile, evidence confidence, and traceable findings

**Suggested capability:** Assessment  
**Dependencies:** #2, #3, #5 (can implement pure functions against fixtures first)  
**Goal:** Owner-readable assessment with traceable source evidence.

**Tasks:** implement six health tiles from plan; unknown states; confidence factors and label precedence; finding objects linked to rows; include rule and policy versions. Ensure missing evidence does not lower health implicitly.

**Acceptance:** clean/thin-file pair has similar cash but different confidence with correct reasons; tile values reproduce from fixture; listed record amounts reconcile to displayed total; no model estimate represented as booked fact.

#### Issue #8 — Cash forecast and warning rules

**Suggested capability:** Assessment / Engine  
**Dependencies:** #3, #6, #7; may start with direct engine fixtures  
**Goal:** Reusable base/stress forecast and transparent warnings.

**Tasks:** forecast event construction with provenance; stress settings explicit and labelled hypothetical; Watch/Alert/Critical/Info rules from config; owner floor; warning explanation with triggering event and replay information.

**Acceptance:** hand-calculated fixture per warning level; floor changes result; engine replay reproduces breach. Never schedules historical receipt already in booked bank events.

#### Issue #9 — Receipt ambiguity, guard-time grouping, robustness and decisive evidence

**Suggested capability:** Decision / Engine  
**Dependencies:** #2, #4, #6; may build against fixture before ledger integration  
**Goal:** Implement corrected central differentiator.

**Tasks:** candidate generation; verified anchors; unapplied alternative rule; conservation/joint assignment enumeration; caps; availability cutoff and information sets; base/stress state simulation using #6; option fee/deadline/repayment events; verdicts and worst-case fee; decisive evidence explanation. Return state provenance and trace IDs.

**Acceptance:** hero two states only due to explicit exclusion evidence; missing exclusion adds alternative; all Section 7.4 outputs; day-8 evidence unavailable at day-4 guard; cap returns incomplete; no partial result presented as complete; all events include costs and provenance.

#### Issue #10 — Consent service, revocation, and audit events

**Suggested capability:** Platform / Backend  
**Dependencies:** #2  
**Goal:** Simulated but enforceable consent path.

**Tasks:** create consent record; scope check against data type/date/purpose; revoke; invalidate derived artifacts; audit consent change and export. Keep UI and API explicitly simulated. State single-user prototype limitations.

**Acceptance:** out-of-scope import rejected; revoked consent blocks reads/exports and invalidates assessments; revocation idempotent; audit record contains no raw ledger data.

#### Issue #11 — Frontend design system and mocked owner demo journey

**Suggested capability:** Frontend / UX  
**Dependencies:** #2 contract examples; no backend module dependency  
**Goal:** Let UI progress in parallel with APIs.

**Tasks:** consent/import/overview/cash/findings/decision/actions/method screens; typed API adapter with fixtures; badges; unknown/incomplete/withheld/stale states; responsive layout; keyboard/focus/accessibility. Include required F11 revenue, F13 working-capital, F16 readiness, F18 stress-indicator, and F17 affordability views (tabs/sections are acceptable). Add a hero-scenario edit panel for floor, extension fee, delay days, and extension payment date. One primary action per screen.

Scenario edits are request-scoped overrides and always marked Hypothetical. They do not mutate the ledger or saved baseline. Every edit reruns the same candidate states and deterministic engine, returns updated paths/verdicts, and shows “Reset to planned scenario.” Invalid inputs or cap hits show explicit errors/incomplete state.

**Acceptance:** full local mock flow works; all demo figures have provenance and synthetic label; decision screen represents states and grid clearly; P0.5/F17 outputs render from contract-matching mock responses; changing each scenario control changes recomputed results where mathematically applicable and never mutates the base fixture.

### 9.4 Milestone M2 — API composition and P0 integration

#### Issue #12 — Implement core and P0.5 API routes and module orchestration

**Suggested capability:** Platform / Backend  
**Dependencies:** #5–#10 as needed  
**Goal:** Expose module services without putting business logic in route handlers.

**Tasks:** implement API contract in Section 8 including P0.5/F17 endpoints; DI/repository boundary; stable error mapping; request IDs; consent and revision guards; idempotency for writes; OpenAPI examples. Ambiguity scenario overrides are validated, bounded, request-scoped, and never persisted.

**Acceptance:** API integration tests cover preview/commit, assessment, finding, forecast, ambiguity, evidence confirmation, revocation, stale revision, idempotency; response schemas match #2.

#### Issue #13 — Connect UI to P0/P0.5 APIs and deliver end-to-end scenario

**Suggested capability:** Full stack integration  
**Dependencies:** #11, #12  
**Goal:** Replace mocks while retaining fixture-based UI tests.

**Tasks:** connect the owner flow; graceful loading/error states; decision screen visualizes two states, stress case, breach and evidence deadline; action links to findings; demo reset path.

**Acceptance:** clean setup runs S1→S7 offline against Meera fixture; no manual database editing; exact expected verdict and balances displayed; revoke hides derived data.

#### Issue #14 — P0/P0.5 fixture, property, API, and claims test suite

**Suggested capability:** Quality  
**Dependencies:** #5–#13  
**Goal:** Guard correctness and prevent regressions.

**Tasks:** unit/property/API/UI smoke tests from plan; deterministic output; money conservation; cash movement exactly once; cutoff and timezone; stale revision; revocation; cap behavior; claims phrases.

**Acceptance:** CI passes from clean checkout; tests compare outputs to ground truth; no broad snapshot-only test in place of numeric assertions.

### 9.5 Milestone M3 — P0.5 required capability coverage before release

Issue numbers #15, #17, #20, #21, and #22 are required P0.5 delivery. Issue #16 is optional P1 and may proceed in parallel only if it does not delay required capability work.

#### Issue #15 — Revenue trend prediction baseline with uncertainty band (F11)

**Required P0.5. API:** `GET /businesses/{id}/revenue-forecast`. **Screen:** Revenue and receivables view. Input is weekly accrued invoice sales, not bank receipts. Minimum implementation compares last-complete-week and 4-week moving-average baseline; choose by a simple validation window when enough data exists, otherwise state fallback. Produce at least an 80% uncertainty band using empirical residuals where available or a clearly labelled conservative fallback band. Show horizon, baseline, data window, observations and limitations. Seasonal naive/ETS and 95% band are enhancements, not required for minimum release.

#### Issue #16 — Invoice payment-timing model (F12)

**Stretch P1 — real ML component.** Implement a scikit-learn logistic discrete-time hazard model for invoice payment timing. Unit of observation is an invoice-week where the invoice remains open; target is full settlement in the next 7 days. A companion `p_any_7d` target may estimate any payment; partial amount fraction uses a simple empirical buyer/age bucket with shrinkage, clearly separated from the classifier. Features available at origin only: invoice age, signed distance from due date, log amount, terms, residual share, month, and buyer history known as of origin.

Use generated 104-week data with planted buyer delay and partial-payment behavior. Split chronologically train/validation/test; fit transforms on train only; tune on validation; evaluate test once. Compare due-date and smoothed historical baselines. Report Brier score/calibration and aggregate collection MAE with buyer-cluster bootstrap intervals where sample size supports it. Synthetic metrics are pipeline checks, never real-world accuracy. If sample size or calibration is inadequate, mark model exploratory and do not let its output decide actions.

**Boundary:** F12 provides only a dated `MODEL_ESTIMATE` collection schedule/distribution. F8/F17 and the deterministic cash engine compute balances, floor breaches, action verdicts and affordability results. The model never approves a loan, chooses an action, changes booked evidence, or overwrites an invoice/receipt. The method screen shows features, training cutoff, split, baseline, metrics, model version, sample counts and limitations. Acceptance includes a no-lookahead canary and deterministic seeded training/evaluation.

#### Issue #17 — Working capital bounds (F13)

**Required P0.5. API:** `GET /businesses/{id}/working-capital`. **Screen:** Working capital summary with component drill-down.

Compute AR + inventory − AP with verified/bounded/unavailable components; allocation uncertainty yields state range; unavailable inputs never treated as zero.

#### Issue #18 — GST/invoice/bank consistency panel (F14)

**Priority after P0.5:** first optional P1 candidate because statutory-data consistency is salient in this domain. API and screen must be included if selected. Only compare compatible periods/definitions; tolerance configurable; output “to investigate” with reasons, not fraud or under-reporting claims.

#### Issue #19 — Integrity pattern review cards (F15)

Implement only supported circular flow, structuring, window-dressing and transfer-inflation patterns; show rows/window; use “pattern for review”; thresholds are configurable, not legal assertions.

#### Issue #20 — Credit-readiness checklist (F16)

**Required P0.5. API:** `GET /businesses/{id}/readiness`. **Screen:** Readiness checklist with policy version and item evidence.

Versioned Met/Not met/Unknown items. Best/worst-case unknown handling; output indeterminate if results differ. Label not lender decision/rank/default prediction. Do not add a weighted score unless core and P0.5 are complete and sensitivity/claims review passes.

#### Issue #21 — Affordability corridor (F17)

**Required P0.5. API:** `POST /businesses/{id}/affordability`. **Screen:** Affordability corridor with editable hypothetical assumptions. Hypothetical loan assumptions only; search base and stress maximums using shared cash engine; withhold if forecast/obligations unsupported; show first failure. No safe-amount claim.

#### Issue #22 — Default-risk stress indicators (F18)

**Required P0.5. API:** `GET /businesses/{id}/stress-indicators`. **Screen:** Stress indicators with source-linked explanations.

Rule-based indicators, Normal/Watch/High, labelled as business-record stress indicators and not default probability.

#### Issue #23 — Printable consented lender-readable evidence page (F19)

**Priority after P0.5:** second optional P1 candidate. A print-friendly HTML page is enough; PDF generation is not required. Export only if consent scope allows; audit generation; include records IDs, assumptions, confidence, open questions, “does not claim” page. No score or lender ranking.

### 9.6 Milestone M4 — optional P1 and release readiness

#### Issue #24 — Observability, performance baselines, and operational limits

Structured safe logs, request IDs, health endpoint, fixture performance benchmark, import limits, ambiguity cap metrics. Record measured values and hardware; state current constraints. No sensitive input logging.

#### Issue #25 — Security/privacy/accessibility pass

Test upload restrictions, consent and revocation, safe error messages, no PII in repo, keyboard/focus/contrast, export audit. Document prototype security boundary.

#### Issue #26 — Offline packaging, clean-machine runbook, demo rehearsal

Provide one-command run/reset, deterministic demo state, no-network rehearsal, three timed rehearsals and backup video. Verify third-party credits and claims policy.

### 9.7 Issues to divide later / roadmap backlog

These stay unassigned and outside the core delivery commitment:

- **#27 — Localization (F20):** English first; Hindi/Marathi only with native-speaker review.
- **#28 — Invoice-financing value under ambiguity (F21):** hypothetical disclosed advance policy; possible vs consistently supported invoice IDs.
- **#29 — Smallest buyer-delay set that breaks floor (F22):** delay grid, max set size 3; “none found within cap” honest result.
- **#30 — AA sandbox connector (F23):** read-only only if free/no contract; test-data badge; otherwise defer.
- **#31 — Grounded LLM paraphrase (F24):** off by default, finding-only input, number/date/ID validation; never decision logic.
- **#32 — Historical replay (F25):** controlled availability-time masking of synthetic records.
- **#33 — Production identity, tenant isolation and deployment hardening:** only if the project continues beyond prototype.
- **#34 — PostgreSQL/background-job migration spike:** only after measurements show SQLite or synchronous jobs are a constraint.

---

## 10. Team division and collaboration model

### 10.1 Assignment policy

The four team members are not assigned by this document. The team should review the issue list and mutually select ownership. A person may own multiple issues, but every issue has one accountable DRI and one independent reviewer. Do not assign based only on title; agree based on interest, experience, time, and willingness to review.

### 10.2 Suggested capability lanes (not person assignments)

To make the team discussion concrete, use four lanes:

1. **Frontend/product experience:** design system, screens, accessibility, API client, UX copy.
2. **Data/ledger:** generator, schemas, parser, validation, immutable revisions.
3. **Engine/decision:** cash simulator, state enumeration, guard-time semantics, robust verdicts.
4. **Assessment/platform/integration:** consent, assessment/findings, API orchestration, persistence, CI/quality and integration.

These are workload lanes, not fixed assignments. The frontend designer/full-stack team member can take issues in both lane 1 and lane 4, but the rest of the team should still own independent backend modules. Reassign after M0 if actual workload differs.

### 10.3 Proposed work order

```text
#1 scaffold/ADR
   ↓
#2 contracts ─────────────┬────────────┬────────────┬────────────┐
                          #4 data      #6 engine    #7 assessment #10 consent
                          #5 ledger    #9 decision   #11 frontend mocks
                              \           |            /       /
                               #12 API composition
                                      ↓
                             #13 end-to-end integration
                                      ↓
                         #14 quality gate → #24–#26 release
```

Some modules can start from fixed fixtures before their upstream issue merges. For example, cash engine begins with the Section 7.4 fixture, and frontend begins with #2 example responses. Avoid blocking a module on database/API wiring if its pure function or UI can be developed against a stable fixture.

### 10.4 PR rules

- One PR should resolve one issue, or a tightly related subtask explicitly linked to it.
- PR description: goal, design choice, files/modules changed, run/test commands, sample output or screenshots, and known limits.
- PRs to `main` require at least one review; contract and architecture PRs require review from affected module owners.
- Do not silently change shared schema. Add a compatibility note and update example payloads/tests.
- Avoid broad reformatting in feature PRs; run formatters only on touched files unless a dedicated cleanup issue exists.
- Feature branch naming: `feat/<issue-number>-short-name` or `fix/<issue-number>-short-name`.
- Never commit real business data, local DB, generated secrets, `.env`, or personal records.

---

## 11. Quality plan and definition of done

### 11.1 Test levels

- **Unit:** validators, confidence/health rules, state generation, fee rules, cash engine.
- **Property:** receipt and invoice conservation; deterministic engine; event order stable under input shuffle.
- **Fixture:** Meera scenario; confidence pair; overdue finding; every warning level; planted issues.
- **API:** preview non-mutation; idempotency; stale revision; revocation; scope checks; error shape.
- **UI:** offline S1→S7 smoke flow; provenance/synthetic labels; incomplete/unknown/withheld states.
- **Operational:** clean-machine offline run, reset, bounded data and ambiguity load, measured response baseline.

### 11.2 Per-issue done criteria

1. Acceptance criteria in GitHub issue pass.
2. Tests cover normal, boundary, error, and unknown/incomplete cases relevant to the feature.
3. Provenance, record trace, and policy/model version are present where applicable.
4. Plain-language UI copy follows Section 12 claims policy.
5. Logs/errors do not expose raw financial data or secrets.
6. Docs/examples update when behavior or contract changes.
7. At least one non-author reviewer approves.

### 11.3 Release gates

| Gate | Required evidence |
|---|---|
| A — Foundation | Scaffold works; lockfiles resolve; contracts and CI stable; hero fixture present |
| B — P0 core | F1–F7 work on demo fixtures; health/confidence/findings/cash forecast visible |
| C — Hero decision | F8–F10 integrated; corrected state count; exact cash fixture; guard-time and incomplete behavior verified |
| D — P0.5 capability coverage | F11, F13, F16, F17, F18 are implemented at minimum release level, exposed through API and UI, and assumptions/limitations documented; F12 is not required |
| D2 — Optional P1 | If time remains, prioritize F14 GST consistency and F19 printable evidence page; F12 ML is a stretch. Optional work does not destabilize P0/P0.5 |
| E — Release | Offline clean run; claims/credits; demo reset; three rehearsals; backup video; no private data in repo |

---

## 12. Claims, language, and demo rules

### 12.1 Allowed claims

- “Prototype using clearly labelled synthetic data.”
- “Transparent, versioned rules and a payment-timing model evaluated as a pipeline check on synthetic data.”
- “Tests an action across the receipt assignments the records still allow.”
- “Designed for future approved connector paths through regulated partners.”

### 12.2 Prohibited claims

- No trained loan-default prediction or probability of default.
- No guaranteed safe loan amount, loan eligibility, lender approval, or bureau rank improvement.
- No “fraud detected”; say “pattern for review” and show evidence/window.
- No live AA/GSTN claims.
- No real-world accuracy/impact claim from synthetic records.
- No competitor superiority or unverified “no product does this” statement.

### 12.3 Demo flow

1. Consent (simulated) and import/checks.
2. Health and confidence side by side.
3. Open overdue/unmatched finding to see exact records.
4. Ambiguous receipt decision grid and cash path; edit the floor/fee/delay/extension date and recompute a hypothetical scenario live, then reset.
5. Show why evidence arrives after guard time; compare Wait/Extend.
6. Show required revenue, working-capital, readiness, stress-indicator, and affordability views; show assumptions/limits. If F12 is built, explain that ML estimates payment timing while deterministic rules/engine decide cash outcomes.
7. Show action plan and method/limits.

---

## 13. Schedule approach

The earlier source plan uses relative weeks and notes that competition dates may change. This document does not assume an unconfirmed calendar. As soon as organisers confirm deadlines and pre-built-code rules, add a dated schedule issue and map milestones to actual dates.

Recommended sequence:

- **Sprint 0:** #1–#3 architecture/contracts/build baseline.
- **Sprint 1:** parallel #4–#11 module builds.
- **Sprint 2:** #12–#14 P0 integration and quality.
- **Sprint 3:** complete required P0.5 issues #15, #17, #20, #21, #22 after P0 interfaces stabilize; keep a release buffer. Optional P1 is only after P0.5.
- **Release week:** #24–#26; bug fixes only.

The most important critical path is `contracts → hero fixture/cash engine → ambiguity service → API integration → demo rehearsal`. Consent, frontend mocks, ledger parsers, and assessment rules can progress in parallel where sample contracts permit.

---

## 14. Open decisions requiring team agreement

1. Confirm final product name and branding.
2. Confirm charting library after a quick accessibility/bundle check.
3. Confirm exact dependency lockfile set and compatibility in Issue #1.
4. Confirm the owner-defined floor presentation and whether ₹40,000 remains the hero floor.
5. Confirm which optional P1 features (especially F12) are realistic after P0.5; P0.5 capability coverage is required.
6. Confirm competition dates, prior-code rules, template and submission format with organisers.
7. Confirm if any optional public dataset is actually needed; default is no.

Do not block M0 on optional datasets or P1 model design. Start P0.5 pure calculations against fixtures where possible. Do block parallel coding on unresolved domain/API contracts.

---

## 15. Coding-agent instructions

Any coding agent working from this repository must:

1. Read this document and the relevant GitHub issue before coding.
2. Stay within the issue’s owned module. Do not rewrite unrelated modules or silently expand scope.
3. Follow the agreed schemas, exact money/time rules, provenance semantics, error contract, and module dependency direction.
4. Never add synthetic data output to a real-performance claim or remove the synthetic label.
5. Never merge ambiguous assignments by choosing the highest-scoring match and presenting it as fact.
6. Never count a receipt’s cash movement twice. Use `cash_movement_id` and test it.
7. Never return a complete ambiguity verdict if any search cap caused truncation.
8. Keep cash simulation pure and deterministic.
9. Add or update tests and docs in the same PR. Do not change public API/schema without noting compatibility impact and updating examples.
10. If requirements are unclear or conflict, stop at the boundary, describe the conflict, and propose the smallest resolution in the PR or issue; do not invent hidden business rules.
11. Do not add authentication, external APIs, cloud services, or an LLM to the core demo without an explicit issue.
12. Report commands actually run and their outcomes. Do not claim tests passed if they were not run.

---

## 16. Glossary

| Term | Meaning |
|---|---|
| Ledger revision | Immutable snapshot of accepted business records |
| Receipt application | Evidence that some receipt amount pays an invoice |
| Cash movement | One inflow/outflow in bank or cash records; referenced once |
| Residual | Unpaid invoice amount after supported applications |
| Available-at time | Earliest time the system can legitimately use a piece of evidence |
| Guard time | Latest time an action must be committed |
| State | One feasible interpretation of ambiguous evidence |
| Information set | States indistinguishable using evidence available at guard time |
| Robust action | Action that keeps cash at/above floor in all supported states |
| Provenance | Booked, verified commitment, model estimate, or hypothetical origin |
| Pipeline check | Synthetic-data test showing implementation behavior, not real-world performance |
| Modular monolith | One deployable application with explicit internal module boundaries |

---

## 17. Source plan mapping

This document is derived from `FIN-06_Implementation_Plan_v2.md`. Feature IDs F1–F25, planted issue IDs PI-01–PI-20, core persona, claims policy, source tiers, API concepts, and reference demo are retained, with corrections in Section 2. The original document’s full competitor research and source appendix remain the research reference; this file is the implementation and agent handoff.
