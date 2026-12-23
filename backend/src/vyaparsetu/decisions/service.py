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
    Invoice,
    OptionResult,
    Receipt,
    State,
    StateRun,
    Verdict,
)

MAX_OPTIONS = 3
MAX_HORIZON = timedelta(days=56)


def _information_sets(
    states: Sequence[State], evidence: Sequence[Evidence], deadline: datetime
) -> tuple[tuple[str, ...], ...]:
    groups: dict[tuple[str, ...], list[str]] = defaultdict(list)
    signals = [
        e
        for e in evidence
        if e.kind == EvidenceKind.REMITTANCE_SIGNAL and utc(e.available_at) <= utc(deadline)
    ]
    for state in states:
        signature = tuple(
            sorted(
                e.id
                for e in signals
                if e.allocations and all(a in state.allocations for a in e.allocations)
            )
        )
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
        if item.kind != EvidenceKind.REMITTANCE_SIGNAL or not item.allocations:
            continue
        matched = tuple(s.id for s in states if all(a in s.allocations for a in item.allocations))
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
    if end - start > MAX_HORIZON or len(options) > MAX_OPTIONS:
        return DecisionResult(
            "INCOMPLETE", reason="horizon or option limit exceeded; narrow the request"
        )
    try:
        states = enumerate_states(invoices, receipts, evidence, start)
    except EnumerationLimit as exc:
        return DecisionResult("INCOMPLETE", reason=f"{exc}; narrow the request")
    if not states:
        return DecisionResult("WITHHELD", evidence=tuple(evidence), reason="no coherent allocation")

    movement_ids = {r.cash_movement_id for r in receipts} | {r.id for r in receipts}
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
            or option.fee_paise is None
            or not option.documented
        ):
            results.append(
                OptionResult(
                    option.id, Verdict.WITHHELD, reason="missing or unsupported option terms"
                )
            )
            continue
        require_paise(option.fee_paise, nonnegative=True)
        fee_at = option.fee_at or deadline
        option_events = list(option.events)
        if option.fee_paise:
            option_events.append(
                CashEvent(
                    f"fee:{option.id}",
                    fee_at,
                    -option.fee_paise,
                    "option_fee",
                    Provenance.VERIFIED_COMMITMENT,
                    (option.id,),
                )
            )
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
                events = [*base_events, *option_events]
                if variant == "stress":
                    events.extend(stress_events)
                for invoice in invoices:
                    residual = invoice.open_paise - applied[invoice.id]
                    if residual == 0:
                        continue
                    at = (
                        (invoice.stress_at or invoice.expected_at)
                        if variant == "stress"
                        else invoice.expected_at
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
                            else invoice.expected_provenance,
                            (invoice.id,),
                        )
                    )
                runs.append(
                    StateRun(
                        state.id, variant, simulate(opening_paise, events, cash_floor_paise, end)
                    )
                )
        if missing:
            results.append(
                OptionResult(option.id, Verdict.WITHHELD, reason="missing future collection timing")
            )
            continue
        failure = next((run for run in runs if run.simulation.breached), None)
        results.append(
            OptionResult(
                option.id,
                Verdict.FAILS_IN_SOME if failure else Verdict.WORKS_IN_ALL,
                tuple(runs),
                _information_sets(states, evidence, deadline),
                failure,
                option.fee_paise,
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
