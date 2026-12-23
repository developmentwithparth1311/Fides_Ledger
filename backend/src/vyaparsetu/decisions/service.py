"""Replay each supported allocation through the shared cash engine."""

from collections import defaultdict
from collections.abc import Sequence
from datetime import datetime, timedelta

from vyaparsetu.cash_engine import CashEvent, Provenance, simulate
from vyaparsetu.cash_engine.models import require_paise, utc
from vyaparsetu.decisions.enumeration import EnumerationLimit, enumerate_states
from vyaparsetu.decisions.models import (
    DecisionOption,
    DecisionResult,
    Evidence,
    EvidenceKind,
    EvidenceTiming,
    FeeRule,
    Invoice,
    LimitDetails,
    OptionResult,
    Receipt,
    State,
    StateRun,
    Verdict,
)

MAX_OPTIONS = 3
MAX_HORIZON = timedelta(days=56)


def _fee_for(rule: FeeRule, invoices: Sequence[Invoice], state: State) -> int:
    require_paise(rule.fixed_paise, nonnegative=True)
    require_paise(rule.basis_points, nonnegative=True)
    if len(set(rule.residual_invoice_ids)) != len(rule.residual_invoice_ids):
        raise ValueError("duplicate fee basis invoice")
    if rule.basis_paise is not None:
        require_paise(rule.basis_paise, nonnegative=True)
        if rule.residual_invoice_ids:
            raise ValueError("fee rule has two bases")
        basis = rule.basis_paise
    else:
        amounts = {i.id: i.open_paise for i in invoices}
        if any(id not in amounts for id in rule.residual_invoice_ids):
            raise ValueError("fee basis invoice is missing")
        basis = sum(amounts[id] for id in rule.residual_invoice_ids)
        basis -= sum(
            a.amount_paise for a in state.allocations if a.invoice_id in rule.residual_invoice_ids
        )
        if rule.basis_points and not rule.residual_invoice_ids:
            raise ValueError("fee rule is missing its basis")
    # Round a fractional paise upward so the fee is never understated.
    return rule.fixed_paise + (basis * rule.basis_points + 9999) // 10000


def _matches(state: State, item: Evidence) -> bool:
    if not item.allocations:
        return False
    actual: dict[tuple[str, str], int] = defaultdict(int)
    required: dict[tuple[str, str], int] = defaultdict(int)
    for allocation in state.allocations:
        actual[allocation.receipt_id, allocation.invoice_id] += allocation.amount_paise
    for allocation in item.allocations:
        required[allocation.receipt_id, allocation.invoice_id] += allocation.amount_paise
    return all(actual[key] >= amount for key, amount in required.items())


def _information_sets(
    states: Sequence[State], evidence: Sequence[Evidence], deadline: datetime
) -> tuple[tuple[str, ...], ...]:
    groups: dict[tuple[str, ...], list[str]] = defaultdict(list)
    signals = [
        e
        for e in evidence
        if e.kind in (EvidenceKind.REMITTANCE_SIGNAL, EvidenceKind.VERIFIED_ALLOCATION)
        and utc(e.available_at) <= utc(deadline)
    ]
    for state in states:
        signature = tuple(sorted(e.id for e in signals if _matches(state, e)))
        groups[signature].append(state.id)
    return tuple(tuple(group) for _, group in sorted(groups.items()))


def _decisive_evidence(
    states: Sequence[State],
    evidence: Sequence[Evidence],
    runs: Sequence[StateRun],
    deadline: datetime,
) -> tuple[EvidenceTiming, ...]:
    """Show signals that distinguish states with different option outcomes."""
    failures = {
        s.id: tuple(r.simulation.breached for r in runs if r.state_id == s.id) for s in states
    }
    findings: list[EvidenceTiming] = []
    for item in sorted(evidence, key=lambda e: (utc(e.available_at), e.id)):
        if item.kind not in (EvidenceKind.REMITTANCE_SIGNAL, EvidenceKind.VERIFIED_ALLOCATION):
            continue
        matched = tuple(s.id for s in states if _matches(s, item))
        other = tuple(s.id for s in states if s.id not in matched)
        if matched and other and any(failures[a] != failures[b] for a in matched for b in other):
            findings.append(
                EvidenceTiming(
                    item.id, item.available_at, utc(item.available_at) <= utc(deadline), matched
                )
            )
    return tuple(findings)


def evaluate(
    *,
    as_of: datetime,
    horizon_end: datetime,
    opening_paise: int,
    cash_floor_paise: int,
    invoices: Sequence[Invoice],
    receipts: Sequence[Receipt],
    evidence: Sequence[Evidence],
    base_events: Sequence[CashEvent],
    options: Sequence[DecisionOption],
    include_stress: bool = True,
    stress_events: Sequence[CashEvent] = (),
) -> DecisionResult:
    """Evaluate fixed, documented options against all feasible states and variants.

    Invoice open amounts exclude prior allocations outside the supplied receipts.
    Opening cash already includes these receipts. Only residual future collections
    are scheduled here. Remittance signals may partition states at a deadline;
    future signals never constrain the initial state search.
    """
    start, end = utc(as_of), utc(horizon_end)
    require_paise(opening_paise)
    require_paise(cash_floor_paise, nonnegative=True)
    if end < start:
        raise ValueError("horizon must not precede the opening balance")
    if len({o.id for o in options}) != len(options):
        raise ValueError("duplicate option ID")
    if end - start > MAX_HORIZON:
        return DecisionResult(
            "INCOMPLETE",
            reason="horizon limit exceeded",
            limit=LimitDetails(
                "horizon_seconds",
                int(MAX_HORIZON.total_seconds()),
                int((end - start).total_seconds() + 0.999999),
            ),
        )
    if len(options) > MAX_OPTIONS:
        return DecisionResult(
            "INCOMPLETE",
            reason="option limit exceeded",
            limit=LimitDetails("options", MAX_OPTIONS, len(options)),
        )
    try:
        states = enumerate_states(invoices, receipts, evidence, start)
    except EnumerationLimit as exc:
        return DecisionResult("INCOMPLETE", reason=str(exc), limit=exc.details)
    if not states:
        return DecisionResult("WITHHELD", evidence=tuple(evidence), reason="no coherent allocation")

    movement_ids = {r.cash_movement_id for r in receipts} | {r.id for r in receipts}
    if any(e.provenance != Provenance.HYPOTHETICAL for e in stress_events):
        raise ValueError("stress events must be labelled HYPOTHETICAL")
    if len({e.id for e in stress_events}) != len(stress_events):
        raise ValueError("duplicate stress event ID")
    for event in (*base_events, *stress_events):
        if utc(event.at) < start:
            raise ValueError("historical events belong in the opening balance")
        if movement_ids.intersection(event.source_record_ids):
            raise ValueError("booked receipt cannot be scheduled again")

    results: list[OptionResult] = []
    for option in sorted(options, key=lambda o: o.id):
        deadline = option.latest_commit_at
        if (
            deadline is None
            or utc(deadline) < start
            or utc(deadline) > end
            or (option.fee_paise is None and option.fee_rule is None)
            or not option.documented
        ):
            results.append(
                OptionResult(
                    option.id, Verdict.WITHHELD, reason="missing or unsupported option terms"
                )
            )
            continue
        if option.fee_paise is not None:
            require_paise(option.fee_paise, nonnegative=True)
        if option.fee_paise is not None and option.fee_rule is not None:
            results.append(
                OptionResult(option.id, Verdict.WITHHELD, reason="conflicting fee terms")
            )
            continue
        try:
            fees = {
                state.id: (
                    _fee_for(option.fee_rule, invoices, state)
                    if option.fee_rule is not None
                    else option.fee_paise or 0
                )
                for state in states
            }
        except ValueError as exc:
            results.append(OptionResult(option.id, Verdict.WITHHELD, reason=str(exc)))
            continue
        fee_at = option.fee_at or deadline
        option_events = list(option.events)
        if any(fees.values()) and not start <= utc(fee_at) <= end:
            results.append(OptionResult(option.id, Verdict.WITHHELD, reason="fee outside horizon"))
            continue
        if any(utc(e.at) < start or utc(e.at) > end for e in option_events):
            results.append(
                OptionResult(option.id, Verdict.WITHHELD, reason="option costs outside horizon")
            )
            continue
        if any(movement_ids.intersection(e.source_record_ids) for e in option_events):
            raise ValueError("booked receipt cannot be scheduled again")
        runs: list[StateRun] = []
        missing = False
        for state in states:
            applied: dict[str, int] = defaultdict(int)
            for allocation in state.allocations:
                applied[allocation.invoice_id] += allocation.amount_paise
            for variant in ("base", "stress") if include_stress else ("base",):
                events = list(base_events)
                if variant == "stress":
                    replacements = {e.id: e for e in stress_events}
                    events = [replacements.pop(e.id, e) for e in events]
                    events.extend(replacements.values())
                if fees[state.id]:
                    events.append(
                        CashEvent(
                            f"fee:{option.id}",
                            fee_at,
                            -fees[state.id],
                            "option_fee",
                            Provenance.VERIFIED_COMMITMENT,
                            (option.id,),
                        )
                    )
                events.extend(option_events)
                for invoice in invoices:
                    residual = invoice.open_paise - applied[invoice.id]
                    if residual == 0:
                        continue
                    due_estimate = invoice.due_at + invoice.buyer_delay if invoice.due_at else None
                    baseline_at = invoice.promised_at or invoice.expected_at or due_estimate
                    at = (
                        invoice.stress_at
                        if variant == "stress" and invoice.stress_at
                        else baseline_at
                    )
                    if at is None or utc(at) < start:
                        missing = True
                        continue
                    events.append(
                        CashEvent(
                            f"collection:{invoice.id}",
                            at,
                            residual,
                            "collection",
                            Provenance.HYPOTHETICAL
                            if variant == "stress" and invoice.stress_at is not None
                            else (
                                Provenance.VERIFIED_COMMITMENT
                                if invoice.promised_at
                                else invoice.expected_provenance
                                if invoice.expected_at
                                else Provenance.MODEL_ESTIMATE
                            ),
                            (invoice.id,),
                        )
                    )
                runs.append(
                    StateRun(
                        state.id,
                        variant,
                        simulate(opening_paise, events, cash_floor_paise, end),
                        fees[state.id],
                    )
                )
        if missing:
            results.append(
                OptionResult(option.id, Verdict.WITHHELD, reason="missing future collection timing")
            )
            continue
        failures = [run for run in runs if run.simulation.breached]
        failure = min(
            failures,
            key=lambda r: (
                0 if r.simulation.opening_below_floor else 1,
                utc(r.simulation.first_breach.event.at) if r.simulation.first_breach else start,
                r.state_id,
                r.variant,
            ),
            default=None,
        )
        results.append(
            OptionResult(
                option.id,
                Verdict.FAILS_IN_SOME if failure else Verdict.WORKS_IN_ALL,
                tuple(runs),
                _information_sets(states, evidence, deadline),
                failure,
                max(fees.values()),
                decisive_evidence=_decisive_evidence(states, evidence, runs, deadline),
            )
        )
    robust = [r for r in results if r.verdict == Verdict.WORKS_IN_ALL]
    selected = min(robust, key=lambda r: (r.worst_fee_paise or 0, r.option_id), default=None)
    return DecisionResult(
        "COMPLETE",
        states,
        tuple(results),
        selected.option_id if selected else None,
        tuple(evidence),
        None if selected else "No option is supported across every state and variant.",
    )
