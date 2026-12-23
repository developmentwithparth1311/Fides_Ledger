"""Enumerate only coherent allocations supported by currently available evidence."""

from collections import defaultdict
from collections.abc import Iterator, Sequence
from datetime import datetime

from vyaparsetu.cash_engine.models import Provenance, require_paise, utc
from vyaparsetu.decisions.models import (
    Allocation,
    Evidence,
    EvidenceKind,
    Invoice,
    LimitDetails,
    Receipt,
    State,
)

MAX_CANDIDATES = 4
MAX_STATES = 64
MAX_RECEIPTS = 8


class EnumerationLimit(ValueError):
    """The search cannot be completed within the documented bounds."""

    def __init__(self, cap: str, limit: int, observed: int) -> None:
        self.details = LimitDetails(cap, limit, observed)
        super().__init__(f"{cap} limit {limit} exceeded (at least {observed})")


def _splits(
    receipt_id: str, candidates: Sequence[tuple[str, int]], amount: int
) -> Iterator[tuple[Allocation, ...]]:
    """Generate exact integer allocations, pruning branches that cannot cover the remainder."""
    suffix = [0] * (len(candidates) + 1)
    for index in range(len(candidates) - 1, -1, -1):
        suffix[index] = suffix[index + 1] + candidates[index][1]

    def visit(
        index: int, left: int, prefix: tuple[Allocation, ...]
    ) -> Iterator[tuple[Allocation, ...]]:
        if left == 0:
            yield prefix
            return
        if index == len(candidates):
            return
        invoice_id, capacity = candidates[index]
        lower = max(0, left - suffix[index + 1])
        upper = min(left, capacity)
        for value in range(lower, upper + 1):
            part = (Allocation(receipt_id, invoice_id, value),) if value else ()
            yield from visit(index + 1, left - value, prefix + part)

    yield from visit(0, amount, ())


def enumerate_states(
    invoices: Sequence[Invoice],
    receipts: Sequence[Receipt],
    evidence: Sequence[Evidence],
    as_of: datetime,
) -> tuple[State, ...]:
    cutoff = utc(as_of)
    if len(receipts) > MAX_RECEIPTS:
        raise EnumerationLimit("receipts", MAX_RECEIPTS, len(receipts))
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
        if not isinstance(item.kind, EvidenceKind):
            raise ValueError("unsupported evidence kind")
        if item.kind != EvidenceKind.SETTLEMENT_ONLY:
            if not item.allocations:
                raise ValueError("allocation evidence requires allocations")
            for allocation in item.allocations:
                require_paise(allocation.amount_paise, nonnegative=True)
                if (
                    allocation.receipt_id != item.receipt_id
                    or allocation.invoice_id not in invoice_map
                    or allocation.amount_paise == 0
                ):
                    raise ValueError("invalid evidence allocation")
            if (
                sum(a.amount_paise for a in item.allocations)
                > receipt_map[item.receipt_id].amount_paise
            ):
                raise ValueError("evidence exceeds receipt amount")
        elif item.allocations:
            raise ValueError("settlement-only evidence cannot specify allocations")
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
            raise EnumerationLimit("candidates", MAX_CANDIDATES, len(candidates))
        candidate_ids = {i.id for i in candidates}
        alternatives: list[tuple[Allocation, ...]] = [
            (Allocation(receipt.id, i.id, remainder),)
            for i in candidates
            if i.open_paise - used_invoice[i.id] >= remainder
        ]
        single_fits = bool(alternatives)
        competing = any(
            other.id != receipt.id
            and other.amount_paise > used_receipt[other.id]
            and any(compatible(other, invoice) for invoice in candidates)
            for other in ordered_receipts
        )
        # A receipt larger than every individual residual must span invoices
        # to be fully settled. Enumerate splits in that case, or when the
        # source explicitly permits splitting even if a single invoice fits.
        capacities = [(i.id, i.open_paise - used_invoice[i.id]) for i in candidates]
        if (
            receipt.allow_split
            or competing
            or (not alternatives and sum(n for _, n in capacities) >= remainder)
        ):
            generated: set[tuple[Allocation, ...]] = set(alternatives)
            for split in _splits(receipt.id, capacities, remainder):
                generated.add(split)
                if len(generated) > MAX_STATES:
                    raise EnumerationLimit(
                        "local allocation alternatives", MAX_STATES, len(generated)
                    )
            alternatives = sorted(generated)
        # When a receipt exceeds every compatible invoice, it may be partly
        # applied and partly unapplied. Preserve those possibilities unless
        # settlement-only evidence rules out the unapplied portion.
        if receipt.id not in settlement_only and (
            receipt.allow_split or competing or not single_fits
        ):
            generated = set(alternatives)
            for applied_amount in range(1, min(remainder - 1, sum(n for _, n in capacities)) + 1):
                for split in _splits(receipt.id, capacities, applied_amount):
                    generated.add(split)
                    if len(generated) > MAX_STATES:
                        raise EnumerationLimit(
                            "local allocation alternatives", MAX_STATES, len(generated)
                        )
            alternatives = sorted(generated)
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
                raise EnumerationLimit("states", MAX_STATES, len(results))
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
    evidence_ids = tuple(
        sorted(
            e.id
            for e in evidence
            if utc(e.available_at) <= cutoff
            and e.kind in (EvidenceKind.SETTLEMENT_ONLY, EvidenceKind.VERIFIED_ALLOCATION)
        )
    )
    return tuple(State(f"S{n}", a, u, evidence_ids) for n, (a, u) in enumerate(sorted(results), 1))
