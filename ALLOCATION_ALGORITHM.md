# JeevaRoute AI — Global Resource Allocation

## Why this agent exists

A one-household-at-a-time approach can consume a vehicle or shelter capacity that would have enabled a better overall plan. The Resource Allocation Agent evaluates the pending household batch jointly.

## Inputs

- Eligible household records, animal counts, consent state and owner-entered special-care notes
- Shelter species capabilities, remaining prototype capacity and listed water / feed / veterinary facilities
- Available demo vehicle capacity

## Hard constraints

1. A household without recorded consent is held for review and excluded from allocation.
2. A shelter must list support for every species in the household inventory.
3. The shelter must have enough remaining prototype capacity units.
4. If owner-entered notes explicitly mention medication, veterinary care, injury, illness or treatment, the shelter must list veterinary support.
5. Each vehicle can be assigned to at most one household within a plan.
6. Shared shelter capacity cannot be exceeded across the selected household batch.

## Objective order

The optimizer compares plans lexicographically:

1. Maximize the number of households with a feasible shelter-and-vehicle proposal.
2. Among equally covered plans, maximize transparent care-attention points.
3. Among those plans, maximize the combined shelter / vehicle fit score.

Care-attention points are not a medical severity score. They are simple workflow flags derived from owner-entered information: explicit veterinary/medical terms, the presence of special-care notes, large-livestock handling context and larger inventories. They do not diagnose animals or replace veterinary triage.

## Ranking

Shelter matching applies hard compatibility and capacity gates, then ranks compatible shelters using the existing weighted score: species compatibility (hard gate / 0.35 base), capacity headroom (up to 0.25), listed care facilities (up to 0.25), and approximate straight-line proximity (up to 0.15). Vehicle fit is the fraction of listed vehicle capacity used by the household. Combined fit is `0.82 × shelter score + 0.18 × vehicle fit`.

## Solver

For batches up to 14 households and 20 available vehicles, the prototype uses memoized exact constrained search. It explores feasible household / shelter / vehicle combinations while tracking remaining capacity and used vehicles. For larger batches, it falls back to a bounded-time deterministic heuristic. The API reports which method it used.

## Preview and apply are separate

`/api/optimization-preview` computes a read-only plan. It temporarily treats only unapproved proposals as re-optimizable in memory; approved, in-transit and arrived cases remain locked. `/api/optimization-apply` cancels only pending proposals, releases those pending reservations, recomputes the batch and persists the new proposals. Human approval is still required before dispatch.

## Limitations

This is a hackathon simulation. Capacity units are invented prototype weights, not standards. Vehicle capacity alone does not establish roadworthiness or suitability. Straight-line distance is not a safe route. Shelter flags are only as accurate as supplied data. The system does not verify official alerts, road closures, flood depth, animal condition or shelter acceptance. It must not be used for real emergency dispatch.
