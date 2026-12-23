"""Enumerate only coherent allocations supported by currently available evidence."""

from collections import defaultdict
from collections.abc import Sequence
from datetime import datetime

from vyaparsetu.cash_engine.models import Provenance, require_paise, utc
from vyaparsetu.decisions.models import (
    Allocation,
    Evidence,
    EvidenceKind,
    Invoice,
    Receipt,
    State,
)

MAX_CANDIDATES = 4
MAX_STATES = 64
MAX_RECEIPTS = 8


class EnumerationLimit(ValueError):
    """The search cannot be completed within the documented bounds."""


def enumerate_states(
    invoices: Sequence[Invoice],
    receipts: Sequence[Receipt],
    evidence: Sequence[Evidence],
    as_of: datetime,
) -> tuple[State, ...]:
    cutoff = utc(as_of)
    if len(receipts) > MAX_RECEIPTS:
        raise EnumerationLimit(f"receipt limit {MAX_RECEIPTS} exceeded")
    invoice_map = {invoice.id: invoice for invoice in invoices}
    receipt_map = {receipt.id: receipt for receipt in receipts}
    if len(invoice_map) != len(invoices) or len(receipt_map) != len(receipts):
        raise ValueError("duplicate invoice or receipt ID")
    if len({r.cash_movement_id for r in receipts}) != len(receipts):
        raise ValueError("receipts must reference distinct cash movements")
    if len({item.id for item in evidence}) != len(evidence):
        raise ValueError("duplicate evidence ID")
    for invoice in invoices:
        require_paise(invoice.open_paise, nonnegative=True)
        if invoice.currency != "INR":
            raise ValueError("only INR invoices are supported")
        if invoice.expected_provenance not in (
            Provenance.VERIFIED_COMMITMENT,
            Provenance.MODEL_ESTIMATE,
            Provenance.HYPOTHETICAL,
        ):
            raise ValueError("future collections cannot be booked cash")
        utc(invoice.issued_at)
        if invoice.expected_at is not None:
            utc(invoice.expected_at)
        if invoice.stress_at is not None:
            utc(invoice.stress_at)
        if invoice.due_at is not None:
            utc(invoice.due_at)
        if invoice.promised_at is not None:
            utc(invoice.promised_at)
    for receipt in receipts:
        require_paise(receipt.amount_paise, nonnegative=True)
        if receipt.currency != "INR":
            raise ValueError("only INR receipts are supported")
        if receipt.amount_paise == 0 or not receipt.cash_movement_id:
            raise ValueError("receipts require a positive amount and cash movement ID")
        if utc(receipt.effective_at) > cutoff:
            raise ValueError("receipt occurs after the booked balance cutoff")

    anchors: list[Allocation] = []
    settlement_only: set[str] = set()
    for item in evidence:
        observed, available = utc(item.observed_at), utc(item.available_at)
        if observed > available or item.receipt_id not in receipt_map:
            raise ValueError("invalid evidence timestamps or receipt reference")
        if available > cutoff:
            continue
        if item.kind == EvidenceKind.SETTLEMENT_ONLY:
            settlement_only.add(item.receipt_id)
        elif item.kind == EvidenceKind.VERIFIED_ALLOCATION:
            if not item.allocations:
                raise ValueError("verified allocation evidence requires allocations")
            for allocation in item.allocations:
                if allocation.receipt_id != item.receipt_id:
                    raise ValueError("evidence allocation references a different receipt")
                anchors.append(allocation)

    used_invoice: dict[str, int] = defaultdict(int)
    used_receipt: dict[str, int] = defaultdict(int)

    def compatible(receipt: Receipt, invoice: Invoice) -> bool:
        return (
            receipt.currency == invoice.currency == "INR"
            and utc(invoice.issued_at) <= utc(receipt.effective_at)
            and (receipt.buyer_token is None or receipt.buyer_token == invoice.buyer_token)
            and (
                receipt.invoice_reference is None
                or receipt.invoice_reference == (invoice.reference or invoice.id)
            )
        )

    for allocation in anchors:
        require_paise(allocation.amount_paise, nonnegative=True)
        if (
            allocation.amount_paise == 0
            or allocation.invoice_id not in invoice_map
            or not compatible(
                receipt_map[allocation.receipt_id], invoice_map[allocation.invoice_id]
            )
        ):
            raise ValueError("invalid verified allocation")
        used_invoice[allocation.invoice_id] += allocation.amount_paise
        used_receipt[allocation.receipt_id] += allocation.amount_paise
    if any(used_invoice[i.id] > i.open_paise for i in invoices) or any(
        used_receipt[r.id] > r.amount_paise for r in receipts
    ):
        raise ValueError("verified allocations exceed available capacity")

    ordered_receipts = sorted(receipts, key=lambda r: r.id)
    choices: list[list[tuple[Allocation, ...]]] = []
    for receipt in ordered_receipts:
        remainder = receipt.amount_paise - used_receipt[receipt.id]
        if remainder == 0:
            choices.append([()])
            continue
        candidates = sorted(
            (i for i in invoices if compatible(receipt, i) and i.open_paise > used_invoice[i.id]),
            key=lambda i: i.id,
        )
        if len(candidates) > MAX_CANDIDATES:
            raise EnumerationLimit(f"candidate limit {MAX_CANDIDATES} exceeded ({len(candidates)})")
        candidate_ids = {i.id for i in candidates}
        alternatives: list[tuple[Allocation, ...]] = [
            (Allocation(receipt.id, i.id, remainder),)
            for i in candidates
            if i.open_paise - used_invoice[i.id] >= remainder
        ]
        for split in receipt.splits:
            if (
                not split
                or any(
                    a.receipt_id != receipt.id
                    or a.invoice_id not in candidate_ids
                    or type(a.amount_paise) is not int
                    or a.amount_paise <= 0
                    for a in split
                )
                or len({a.invoice_id for a in split}) != len(split)
                or sum(a.amount_paise for a in split) != remainder
            ):
                raise ValueError("invalid explicitly supported split")
            alternatives.append(tuple(sorted(split)))
        if receipt.id not in settlement_only:
            alternatives.append(())
        choices.append(sorted(set(alternatives)))

    results: set[tuple[tuple[Allocation, ...], tuple[tuple[str, int], ...]]] = set()

    def visit(index: int, allocations: tuple[Allocation, ...]) -> None:
        if index == len(ordered_receipts):
            applied: dict[str, int] = defaultdict(int)
            for a in allocations:
                applied[a.receipt_id] += a.amount_paise
            unapplied = tuple(
                (r.id, r.amount_paise - applied[r.id])
                for r in ordered_receipts
                if r.amount_paise > applied[r.id]
            )
            results.add((tuple(sorted(allocations)), unapplied))
            if len(results) > MAX_STATES:
                raise EnumerationLimit(
                    f"state limit {MAX_STATES} exceeded (at least {len(results)})"
                )
            return
        for choice in choices[index]:
            if any(
                used_invoice[a.invoice_id] + a.amount_paise > invoice_map[a.invoice_id].open_paise
                for a in choice
            ):
                continue
            for a in choice:
                used_invoice[a.invoice_id] += a.amount_paise
            visit(index + 1, allocations + choice)
            for a in choice:
                used_invoice[a.invoice_id] -= a.amount_paise

    visit(0, tuple(anchors))
    return tuple(State(f"S{n}", a, u) for n, (a, u) in enumerate(sorted(results), 1))
