from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from vyaparsetu.cash_engine import CashEvent, Provenance
from vyaparsetu.decisions.models import (
    Allocation,
    DecisionOption,
    Evidence,
    EvidenceKind,
    Invoice,
    Receipt,
    Verdict,
)
from vyaparsetu.decisions.service import evaluate

START = datetime(2027, 1, 1, tzinfo=UTC)


def day(n: int) -> datetime:
    return START + timedelta(days=n)


def cash(id: str, n: int, rupees: int) -> CashEvent:
    return CashEvent(id, day(n), rupees * 100, id, Provenance.MODEL_ESTIMATE, (id,))


def hero() -> dict:
    invoices = (
        Invoice("INV-101", "buyer", day(-5), 5_000_000, day(8), day(15)),
        Invoice("INV-102", "buyer", day(-4), 5_000_000, day(20)),
    )
    receipt = Receipt("RCPT-77", "buyer", day(0), 5_000_000, "bank-77")
    evidence = (
        Evidence(
            "settlement",
            EvidenceKind.SETTLEMENT_ONLY,
            receipt.id,
            day(0),
            day(0),
            source_record_ids=("remittance",),
        ),
        Evidence(
            "later",
            EvidenceKind.REMITTANCE_SIGNAL,
            receipt.id,
            day(8),
            day(8),
            (Allocation(receipt.id, "INV-101", 5_000_000),),
            ("future-remittance",),
        ),
    )
    events = tuple(
        [cash(f"a-wages-{n}", n, -8000) for n in (3, 10, 17)]
        + [cash(f"regular-{n}", n, 20000) for n in (5, 12, 19)]
        + [cash("z-rent", 10, -15000), cash("emi", 15, -12000)]
    )
    options = (
        DecisionOption("Wait", day(4), (cash("supplier-wait", 6, -55000),), 0),
        DecisionOption("Extend", day(4), (cash("supplier-extend", 21, -55000),), 110000, day(21)),
    )
    return dict(
        as_of=START,
        horizon_end=day(21),
        opening_paise=9_000_000,
        cash_floor_paise=4_000_000,
        invoices=invoices,
        receipts=(receipt,),
        evidence=evidence,
        base_events=events,
        options=options,
    )


def test_reference_scenario_and_guard_time() -> None:
    result = evaluate(**hero())
    assert result.status == "COMPLETE"
    assert len(result.states) == 2
    assert result.selected_option_id == "Extend"
    options = {o.option_id: o for o in result.options}
    extend, wait = options["Extend"], options["Wait"]
    assert extend.verdict == Verdict.WORKS_IN_ALL
    assert extend.worst_fee_paise == 110000
    assert wait.verdict == Verdict.FAILS_IN_SOME
    assert wait.decisive_evidence[0].evidence_id == "later"
    assert not wait.decisive_evidence[0].by_deadline
    assert len(extend.information_sets) == 1
    assert len(extend.information_sets[0]) == 2
    states = {s.id: s.allocations[0].invoice_id for s in result.states}
    for run in extend.runs:
        expected_min = (
            7_900_000 if states[run.state_id] == "INV-101" or run.variant == "stress" else 8_200_000
        )
        assert run.simulation.minimum_paise == expected_min
        assert run.simulation.ending_paise == 9_290_000
        assert not run.simulation.breached
    for run in wait.runs:
        should_fail = states[run.state_id] == "INV-101" or run.variant == "stress"
        if should_fail:
            assert run.simulation.first_breach is not None
            assert run.simulation.first_breach.event.at == day(10)
            assert run.simulation.first_breach.balance_paise == 3_900_000
            assert run.simulation.minimum_paise == 2_400_000
        else:
            assert run.simulation.minimum_paise == 4_700_000
    assert all(p.event.id != "bank-77" for r in extend.runs for p in r.simulation.path)


def test_removing_exclusion_adds_unapplied_state() -> None:
    data = hero()
    data["evidence"] = data["evidence"][1:]
    result = evaluate(**data)
    assert len(result.states) == 3
    assert any(s.unapplied == (("RCPT-77", 5_000_000),) for s in result.states)


def test_evidence_available_at_deadline_is_inclusive() -> None:
    data = hero()
    data["evidence"] = (
        data["evidence"][0],
        replace(data["evidence"][1], available_at=day(4), observed_at=day(4)),
    )
    result = evaluate(**data)
    assert len(result.options[0].information_sets) == 2
    assert len(result.states) == 2


def test_verified_allocation_and_joint_capacity() -> None:
    data = hero()
    data["evidence"] = (
        Evidence(
            "verified",
            EvidenceKind.VERIFIED_ALLOCATION,
            "RCPT-77",
            day(0),
            day(0),
            (Allocation("RCPT-77", "INV-101", 5_000_000),),
        ),
    )
    result = evaluate(**data)
    assert len(result.states) == 1
    assert result.states[0].allocations[0].invoice_id == "INV-101"
    data = hero()
    data["receipts"] = (*data["receipts"], Receipt("R2", "buyer", day(0), 5_000_000, "bank-2"))
    result = evaluate(**data)
    for state in result.states:
        applied = [a.invoice_id for a in state.allocations]
        assert len(applied) == len(set(applied))


def test_limits_withhold_and_no_double_counting() -> None:
    data = hero()
    data["invoices"] = tuple(
        Invoice(f"I{i}", "buyer", day(-1), 5_000_000, day(10)) for i in range(5)
    )
    assert evaluate(**data).status == "INCOMPLETE"
    data = hero()
    data["horizon_end"] = day(57)
    assert evaluate(**data).status == "INCOMPLETE"
    data = hero()
    data["options"] = (replace(data["options"][0], fee_paise=None),)
    assert evaluate(**data).options[0].verdict == Verdict.WITHHELD
    data = hero()
    data["base_events"] = (
        *data["base_events"],
        CashEvent("duplicate", day(1), 5_000_000, "receipt", Provenance.BOOKED, ("bank-77",)),
    )
    with pytest.raises(ValueError, match="booked receipt"):
        evaluate(**data)


def test_state_limit_returns_no_partial_verdict() -> None:
    data = hero()
    data["invoices"] = tuple(
        Invoice(f"I{i}", "buyer", day(-1), 50_000_000, day(10)) for i in range(4)
    )
    data["receipts"] = tuple(Receipt(f"R{i}", "buyer", day(0), 100, f"B{i}") for i in range(3))
    data["evidence"] = ()
    result = evaluate(**data)
    assert result.status == "INCOMPLETE"
    assert not result.states and not result.options and result.selected_option_id is None
