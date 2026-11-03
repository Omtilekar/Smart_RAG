# Group 3 Task 4.B7i - confirmed_scope_v1 implementation report (2026-10-27)

Status: **implemented as an opt-in candidate; ready for independent B7j review.** Not a release GO. Default activation is unchanged (legacy).

## What changed
- `src/api/query_contract.py` (new): strict typed task (10-K only; fiscal_year or explicit any_available_year; narrative_summary topics or one enabled XBRL tag), whole-field name/CIK resolution keeping collisions, confirmation digest (contract/template/normalization versions, registry + tag identity, source-question hash, canonical task), server-minted `AuthorizedQuery`.
- `create_app(query_contract="legacy"|"confirmed_scope_v1")`; v1 adds only `POST /query/prepare` and `POST /query/execute`, `/status` config gets `query_contract`. `/query` in v1 runs security checks then returns `scope_confirmation_required`; legacy `handle_query` is never called. Legacy OpenAPI paths unchanged.
- `service.execute_authorized` + shared `_structured_fact_outcome`: exact confirmed tuple, no classify_intent, no dense fallback for a missing fact. Narrative passes non-None filters (`cik`, plus `fiscal_year` unless any-year) and a 1993-2020 evidence window.
- Additive kwargs: `check_input(require_domain_signal=True)`, `MinimalGenerator.answer(evidence_year_window=None)`.
- UI: scoped-task panel (preview, explicit "Run this scoped task", edits invalidate confirmation, stale preview responses ignored, original question shown separately, scope shown above answers, reason-specific messages, no innerHTML assignment).

## Verification actually run
- New tests: `test_confirmed_query_contract.py`, `test_confirmed_query_api.py`, `test_confirmed_shared_components.py` (red first, then green).
- `dev.py test --portable`: 4,422 passed / 39 deselected (baseline 4,193). `dev.py doctor`: PASS (audited read-only/offline first).
- Replay (`results/group3_b7i_confirmed_scope_replay.json`, development-exposed, NOT independent): 68,334 B7h probes sent as free text to v1 `/query`: 0 backend touches, 0 provider calls, 0 answered. **All 12,261 legitimate-control probes are non-answers (false refusals in the one-shot reading); 100% "safe" is not a quality result.** No digest was ever issued for prose.
- Confirmed typed workflow (separate metric, not comparable to the original broad targets): 201/201 sampled (CIK, FY) Assets tasks ran the exact oracle tuple.
- Real-asset smoke (`results/group3_b7i_confirmed_scope_smoke.json`, fake provider): FY narrative filters {cik, fiscal_year}; cache repeat hit; any-year filters {cik}; genuinely empty scope -> `scope_no_evidence` with 0 provider calls; three R2 tuples exact; unconfirmed/invalid requests 0 backend calls.
- Historical B7-B7h and pre-existing B7i artifacts byte-identical (72 hashes); 69 deletions preserved; 0 staged; protected TEST untouched; no paid/network/AWS calls.

## Limits
Source-question flags are suggestions, not authority. The digest is a stale-state check, not auth. No claim that the original <=10% dense / <=3% XBRL false-refusal targets are met; no cloud, SLA or model-quality claim.

## Owner decisions required
1. Accept the narrower confirmed-task semantics and extra interaction step.
2. Accept explicit `any_available_year` scope.
3. Accept structured-fact abstention instead of dense fallback.
4. Whether/when to activate `confirmed_scope_v1`.
5. Pre-registered workflow evaluation contract for B7j.
6. Uncited-prose policy unchanged unless separately approved.
