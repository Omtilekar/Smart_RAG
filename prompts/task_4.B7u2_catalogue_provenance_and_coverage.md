# Task 4.B7u2 — Entity catalogue provenance and separate coverage

**Proposed future milestone. Execute only after separate user approval.** Depends on B7u1's product/rubric decisions. Read the B7u ADR, research matrix and evaluation protocol. External reference-data acquisition, downloads and external writes need their own authorization; this prompt does not grant it.

## Objective

Make entity selection reviewable without assuming the XBRL submissions population equals historical dense coverage. Reuse `build_production_gazetteer`, collision preservation, and `src/router/aliases.py`'s validation ideas. Do not create a parallel identity authority.

## Work and scope

- Snapshot a new catalogue derived from approved read-only sources; leave frozen SEC/index inputs and existing alias registry unchanged.
- For every reviewed alias retain literal/normalized name, CIK candidate set, official provenance, snapshot date, effective dates or explicit unknown, alias type, independent reviewers and collision/common-word risk.
- Distinguish present ticker, former legal name, brand, subsidiary and parent. Never infer ticker/CIK from a familiar SEC name or current ownership.
- Represent dense membership and XBRL fact eligibility separately, including unverified/absent. Read existing metadata; do not rebuild or re-embed the 10.49M-row index. Any potentially expensive metadata enumeration must have an approved bounded read plan.
- Preserve shared historical names and all plausible CIKs. Evaluate the 31 old approved aliases as development material, not independent truth. Keep disputed aliases quarantined.

## Deliverables and acceptance

Produce a new versioned catalogue proposal and provenance/coverage report. Unit checks must cover duplicate normalized names, historical collisions, ordinary-word mentions, unknown/legacy entities, explicit CIK/name conflict, date uncertainty, unavailable coverage, and order invariance. A known dense-only or unverified entity must not be falsely described as absent solely because it lacks an XBRL submission entry. Independently adjudicate all new aliases used in a user-facing suggestion.

Integration, if subsequently approved, must reach `dependencies.py`, `ContractEngine` company choices, UI search/readback, catalogue identity in plans/cache semantics as applicable, and relevant fixtures/tests. Existing validators/executor stay authoritative; no arbitrary fuzzy result authorizes execution.

## Stop, risk and rollback

Stop alias integration on missing rights/provenance, unresolved identity/date ambiguity or reviewer disagreement. Risks: merger/brand remapping, silent candidate truncation and false coverage claims. Rollback is to remove the new catalogue selection, retain the existing immutable snapshot and offer manual verified CIK selection. No guessed alias fallback. Estimate catalogue engineering after approved data scope separately from annotation; no downloads, index writes or protected TEST access in an unapproved phase.
