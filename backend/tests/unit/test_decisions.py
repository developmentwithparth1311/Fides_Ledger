from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from vyaparsetu.cash_engine import CashEvent, Provenance
from vyaparsetu.decisions.models import (
    Allocation,
    DecisionOption,
    Evidence,
    EvidenceKind,
    FeeRule,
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
    data["invoices"] = tuple(replace(i, open_paise=5) for i in data["invoices"])
    data["receipts"] = (
        replace(data["receipts"][0], amount_paise=5),
        Receipt("R2", "buyer", day(0), 5, "bank-2"),
    )
    data["evidence"] = (
        data["evidence"][0],
        Evidence("settled2", EvidenceKind.SETTLEMENT_ONLY, "R2", day(0), day(0)),
    )
    result = evaluate(**data)
    assert result.status == "COMPLETE" and result.states
    for state in result.states:
        for invoice in data["invoices"]:
            assert sum(a.amount_paise for a in state.allocations if a.invoice_id == invoice.id) <= 5


def test_limits_withhold_and_no_double_counting() -> None:
    data = hero()
    data["evidence"] = data["evidence"][:1]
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


def test_reference_and_explicit_split_conserve_amounts() -> None:
    data = hero()
    data["receipts"] = (replace(data["receipts"][0], invoice_reference="INV-102"),)
    result = evaluate(**data)
    assert len(result.states) == 1
    assert result.states[0].allocations[0].invoice_id == "INV-102"

    data = hero()
    split = (
        Allocation("RCPT-77", "INV-101", 2_000_000),
        Allocation("RCPT-77", "INV-102", 3_000_000),
    )
    data["receipts"] = (replace(data["receipts"][0], splits=(split,)),)
    result = evaluate(**data)
    assert len(result.states) == 3
    assert any(s.allocations == split for s in result.states)
    assert all(sum(a.amount_paise for a in s.allocations) == 5_000_000 for s in result.states)


def test_fee_rule_uses_state_residual_and_selects_worst_case() -> None:
    data = hero()
    option = replace(
        data["options"][1],
        fee_paise=None,
        fee_rule=FeeRule(fixed_paise=100, basis_points=125, residual_invoice_ids=("INV-101",)),
    )
    data["options"] = (option,)
    result = evaluate(**data).options[0]
    assert result.worst_fee_paise == 62_600
    assert {run.fee_paise for run in result.runs} == {100, 62_600}
    for run in result.runs:
        fees = [p.event.amount_paise for p in run.simulation.path if p.event.kind == "option_fee"]
        assert fees == [-run.fee_paise]
    data["options"] = (replace(option, fee_rule=FeeRule(basis_points=100)),)
    assert evaluate(**data).options[0].verdict == Verdict.WITHHELD


def test_collection_timing_precedence_and_stress_replacement() -> None:
    data = hero()
    data["invoices"] = tuple(
        replace(
            i,
            expected_at=None,
            stress_at=None,
            due_at=day(12),
            buyer_delay=timedelta(days=2),
            promised_at=day(9) if i.id == "INV-101" else None,
        )
        for i in data["invoices"]
    )
    data["stress_events"] = (
        CashEvent(
            "regular-5", day(7), 2_000_000, "regular", Provenance.HYPOTHETICAL, ("regular-5",)
        ),
    )
    result = evaluate(**data)
    for run in result.options[0].runs:
        collections = [p.event for p in run.simulation.path if p.event.kind == "collection"]
        assert len(collections) == 1
        collection = collections[0]
        if collection.source_record_ids == ("INV-101",):
            assert collection.at == day(9)
            assert collection.provenance == Provenance.VERIFIED_COMMITMENT
        else:
            assert collection.at == day(14)
            assert collection.provenance == Provenance.MODEL_ESTIMATE
        regular = [p.event for p in run.simulation.path if p.event.id == "regular-5"]
        assert len(regular) == 1
        assert regular[0].at == day(7 if run.variant == "stress" else 5)


def test_option_and_missing_timing_limits() -> None:
    data = hero()
    data["options"] = tuple(replace(data["options"][0], id=str(i)) for i in range(4))
    assert evaluate(**data).status == "INCOMPLETE"
    data = hero()
    data["invoices"] = tuple(replace(i, expected_at=None, stress_at=None) for i in data["invoices"])
    assert all(o.verdict == Verdict.WITHHELD for o in evaluate(**data).options)


def test_partial_verified_anchor_and_input_order_are_preserved() -> None:
    data = hero()
    data["evidence"] = (
        Evidence(
            "anchor",
            EvidenceKind.VERIFIED_ALLOCATION,
            "RCPT-77",
            day(0),
            day(0),
            (Allocation("RCPT-77", "INV-101", 1_000_000),),
        ),
    )
    result = evaluate(**data)
    assert all(Allocation("RCPT-77", "INV-101", 1_000_000) in s.allocations for s in result.states)
    data["invoices"] = tuple(reversed(data["invoices"]))
    data["options"] = tuple(reversed(data["options"]))
    assert evaluate(**data) == result


def test_stress_cannot_replace_an_option_fee() -> None:
    data = hero()
    data["options"] = (data["options"][1],)
    data["stress_events"] = (
        CashEvent("fee:Extend", day(21), 0, "stress", Provenance.HYPOTHETICAL, ("stress",)),
    )
    with pytest.raises(ValueError, match="duplicate cash event"):
        evaluate(**data)


def test_verified_evidence_at_guard_partitions_states_without_lookahead() -> None:
    data = hero()
    data["evidence"] = (
        data["evidence"][0],
        replace(
            data["evidence"][1],
            kind=EvidenceKind.VERIFIED_ALLOCATION,
            observed_at=day(4),
            available_at=day(4),
        ),
    )
    result = evaluate(**data)
    assert len(result.states) == 2
    assert len(result.options[0].information_sets) == 2
    assert result.options[1].decisive_evidence[0].by_deadline
    data["evidence"] = (data["evidence"][0], replace(data["evidence"][1], available_at=day(5)))
    result = evaluate(**data)
    assert len(result.options[0].information_sets) == 1


def test_required_split_is_generated_and_conserves_paise() -> None:
    data = hero()
    data["invoices"] = (
        Invoice("I1", "buyer", day(-1), 3, day(8)),
        Invoice("I2", "buyer", day(-1), 3, day(8)),
    )
    data["receipts"] = (Receipt("R", "buyer", day(0), 4, "bank"),)
    data["evidence"] = (Evidence("settled", EvidenceKind.SETTLEMENT_ONLY, "R", day(0), day(0)),)
    result = evaluate(**data)
    assert len(result.states) == 3
    assert all(sum(a.amount_paise for a in s.allocations) == 4 for s in result.states)
    assert all(not s.unapplied and s.evidence_ids == ("settled",) for s in result.states)


def test_split_search_limit_and_explicit_split_permission() -> None:
    data = hero()
    data["invoices"] = (
        Invoice("I1", "buyer", day(-1), 1000, day(8)),
        Invoice("I2", "buyer", day(-1), 1000, day(8)),
    )
    data["receipts"] = (Receipt("R", "buyer", day(0), 1000, "bank", allow_split=True),)
    data["evidence"] = (Evidence("settled", EvidenceKind.SETTLEMENT_ONLY, "R", day(0), day(0)),)
    result = evaluate(**data)
    assert result.status == "INCOMPLETE" and not result.options
    assert result.limit is not None
    assert result.limit.limit == 64 and result.limit.observed == 65
    data["receipts"] = (replace(data["receipts"][0], allow_split=False),)
    assert len(evaluate(**data).states) == 2


def test_limit_details_cover_options_horizon_and_candidates() -> None:
    data = hero()
    data["horizon_end"] = day(57)
    assert evaluate(**data).limit.cap == "horizon_seconds"
    data = hero()
    data["options"] = tuple(replace(data["options"][0], id=str(i)) for i in range(4))
    assert evaluate(**data).limit.cap == "options"
    data = hero()
    data["invoices"] = tuple(Invoice(str(i), "buyer", day(-1), 5_000_000, day(8)) for i in range(5))
    data["evidence"] = data["evidence"][:1]
    result = evaluate(**data)
    assert result.limit.cap == "candidates" and result.limit.observed == 5


def test_partial_application_preserves_unapplied_remainder() -> None:
    data = hero()
    data["invoices"] = (Invoice("I1", "buyer", day(-1), 3, day(8)),)
    data["receipts"] = (Receipt("R", "buyer", day(0), 5, "bank"),)
    data["evidence"] = ()
    result = evaluate(**data)
    assert len(result.states) == 4
    assert {sum(a.amount_paise for a in s.allocations) for s in result.states} == {0, 1, 2, 3}
    assert all(
        sum(a.amount_paise for a in s.allocations) + dict(s.unapplied)["R"] == 5
        for s in result.states
    )


def test_joint_competition_can_require_a_split() -> None:
    data = hero()
    data["invoices"] = (
        Invoice("I1", "buyer", day(-1), 4, day(8)),
        Invoice("I2", "buyer", day(-1), 2, day(8)),
    )
    data["receipts"] = (
        Receipt("R1", "buyer", day(0), 3, "B1"),
        Receipt("R2", "buyer", day(0), 3, "B2", invoice_reference="I1"),
    )
    data["evidence"] = tuple(
        Evidence(f"E{i}", EvidenceKind.SETTLEMENT_ONLY, f"R{i}", day(0), day(0)) for i in (1, 2)
    )
    result = evaluate(**data)
    assert len(result.states) == 1
    assert result.states[0].allocations == (
        Allocation("R1", "I1", 1),
        Allocation("R1", "I2", 2),
        Allocation("R2", "I1", 3),
    )
