# ADR-0001: Modular Monolith Architecture & Local Demo Baseline

- **Status:** Accepted
- **Date:** 2026-12-23
- **Issue:** #1 — Architecture decisions, repository scaffold, and CI

## Context

VyaparSetu is an owner-facing MSME financial health and cash-decision prototype built by a four-person team for TechFiesta ’27 (FT-06). The prototype must run cleanly offline on a single machine, demonstrate deterministic cash simulation under receipt ambiguity, and cover all eight organiser-listed capabilities (P0 + P0.5) without overclaiming production credit scoring, AA/GSTN connectivity, or multi-tenant infrastructure.

## Decision

We will build VyaparSetu as a **modular monolith**:

1. **Single Backend Service (`backend/`):** FastAPI + Pydantic + SQLAlchemy + SQLite, organized into explicit domain modules with unidirectional dependencies:
   - `core/` & `schemas/` — shared config, clock, IDs, safe logging, and domain DTOs.
   - `cash_engine/` — **strictly pure functional library** (integer paise, deterministic ordering, zero DB/filesystem/HTTP/random/pandas/sklearn imports).
   - `consent/` — simulated consent grants, scope checks, revocation, and audit events.
   - `ledger/` — CSV/JSON parsing, validation, non-mutating preview, and immutable `LedgerRevision` commits.
   - `decisions/` — candidate generation, guard-time information sets, bounded state enumeration, and robustness verdicts (always delegates balance simulation to `cash_engine`).
   - `assessment/` & `findings/` — health profile, separate evidence confidence, forecasts, warnings, P0.5 capability calculators, and traceable findings/actions.
   - `api/` — thin route handlers orchestrating services, enforcing consent/revision guards, `request_id`, and `Idempotency-Key` semantics.
2. **Single Frontend Application (`frontend/`):** React + TypeScript + Vite SPA consuming typed HTTP JSON contracts under `/api/v1`. Business rules never live in React components.
3. **Single Local Relational Store:** SQLite with foreign keys enabled (`PRAGMA foreign_keys = ON`) and explicit transaction boundaries for immutable revisions, optimistic concurrency (`409 STALE_REVISION`), and write idempotency.

## Local Demo Assumptions & Operational Targets

- **Audience & deployment:** Single-owner local offline competition demo (simulated consent; clearly labelled synthetic data).
- **Bounded inputs:** Max 10 MB upload body; CSV/JSON only; max 5,000 rows per file; max 20,000 rows per business revision.
- **Ambiguity engine hard caps:** Max 4 candidate invoices, max 64 feasible states, max 3 decision options, max 56-day horizon. Reaching any cap returns `status=INCOMPLETE`; partial enumeration never yields a complete verdict.
- **Performance target (local baseline, not production SLA):** P0 API p95 latency below 2 seconds on the fixed synthetic hero fixture, excluding cold startup.
- **Privacy & safety:** No real PII or financial rows committed; logs and error responses never echo raw financial rows, bank references, uploaded payloads, or secrets.

## Consequences

- **Positive:** Fast local startup, zero network dependencies during demo, straightforward end-to-end testing, and clear module boundaries enabling parallel team development after Issue #2.
- **Trade-offs:** SQLite is not intended for multi-host concurrent writes; heavy forecasting jobs run synchronously in the prototype.

## Future Scale-Out Path (Not Implemented in Prototype)

If VyaparSetu evolves beyond a local competition prototype and measurements show constraints, the modular boundaries allow incremental extraction without rewriting core domain logic:

- Move expensive forecasting or ML training jobs to a background worker queue.
- Migrate persistence from SQLite to PostgreSQL with connection pooling for multi-user concurrency.
- Store large original uploads in object storage referenced by immutable `source_hashes`.
- Add production identity, tenant isolation, rate limiting, and revision-keyed caching.
- Integrate regulated Account Aggregator (AA) and GSTN connectors via approved partners.
