# Cash engine and decision calculations

The pure Python modules implement issues #6 and #9, with the shared forecast
calculation for #8. API and UI integration remain with the integration issues.

## Cash paths

`cash_engine.simulate` takes an opening booked balance, signed integer paise
events, a floor and an inclusive horizon. Timestamps must include a timezone.
Events at the same instant are ordered by inflow before outflow, then ID.
The opening balance and each event contribute to the minimum. A balance equal
to the floor passes. The result includes the full path and the first event
below the floor. An opening balance below the floor is reported separately.

The caller supplies the booked opening balance and future movements. The
decision and forecast layers reject known booked receipt references in future
events. A receipt application changes invoice residuals only.

## Decisions

`decisions.service.evaluate` takes an immutable snapshot as of a timestamp.
Invoice open amounts must already exclude allocations outside the supplied
receipts. Explicit verified allocations are anchored first. Compatible invoices
can receive the remaining receipt in full, and explicitly supplied splits can
also be considered. An unapplied remainder is allowed unless available evidence
establishes settlement only. Arbitrary unobserved paise-level splits are outside
this prototype's candidate policy. Supply supported splits when needed.
An explicit invoice reference restricts candidates to the matching reference.

Joint enumeration enforces invoice capacity. Limits are four candidates per
receipt, eight receipts, 64 states, three options and a 56-day horizon. A limit
returns INCOMPLETE without a winner. Missing collection timing or option terms
withholds the affected verdict. Future collections use invoice residuals only.
Scenario timing overrides are hypothetical. The baseline timing can carry
verified-commitment or model-estimate provenance. Collection timing prefers a
documented promise, then an estimate, then the due date plus buyer delay.

Options accept a fixed fee or a fee rule with a fixed amount and basis points
on a specified amount or the remaining balances of named invoices. Fractional
paise round upward. Each state records its fee and selection uses the maximum
fee across states.

Remittance signals available by each option's deadline partition its
information sets. Later signals can appear in the explanation of differing
outcomes, with their availability time, but cannot constrain the current
states. A fixed option passes only if every state and requested variant passes.
The lowest-fee passing option is selected, with ID as a deterministic tie break.

## Forecast warnings

`assessment.forecast.forecast` replays the base events and optional hypothetical
stress replacements or additions through the same simulator. Its configurable
prototype policy marks a breach within three days Critical, a later breach
Alert, and a minimum below the floor plus the warning buffer Watch. The default
buffer is ₹10,000. Other cases are Info. These thresholds are provisional until
the shared policy issue establishes the final values.

The tests include the Section 7.4 reference scenario, cutoff equality,
unapplied alternatives, joint capacity, cap handling, warning levels,
booked-cash exclusion and property checks for conservation and ordering.
