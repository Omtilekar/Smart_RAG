# Group 3 Task 4.B6 — Safety-gated production routing integration

Aggregates: `results/group3_b6_integration_review.json`, `results/group3_b6_live_smoke.json`. Tests: `tests/test_b6_routing_integration.py`
(54), plus updated `tests/test_concept_matching.py`, `test_api_dependencies.py`. Smoke: `scripts/smoke_b6_routing_integration.py`.

## Per-feature status

| Feature | Status |
|---|---|
| `concept_integration` (B4 R2 in the structured-XBRL route) | **GO** |
| `company_collision_fix` (shared exact names ambiguous on every route) | **GO** |
| `comparison_guard` (comparison / multi-entity / multi-period refusal before either route) | **GO** |
| `alias_promotion` (B5) | **NO-GO** — stays offline and disabled |
| `production_smoke` (real Qwen retriever + real XBRL index, fake provider) | **PASS**, 19 requests |
| `portable_regression` | PASS — 2,698 passed, 39 deselected (+1 deselected: the new `local_data` test) |
| `non_generation_regression` | PASS — 2,736 passed, 0 failed, 1 deselected |
| Gate B preservation | **GO** |

## Why alias promotion is NO-GO

The gate requires independent (non-author) approval records for every alias and an independently authored blind probe set. Neither exists in the
repository; B5's 31 aliases were reviewed by the developer session and its 49 probes were developer-authored. Self-certification is not allowed, so
nothing was wired: no live module imports `src.router.aliases` (tested), `/status` reports `company_alias_resolution: "disabled"`, and there is no
half-enabled switch. "Microsoft" therefore still gets `scope_company_required`. Needed to revisit: independent adjudication records (alias, CIK, legal name,
source, reviewer, date, collision risk) and a held-out probe set covering aliases, competing CIKs, non-company usage, mergers, forms and comparisons.

## Call graph (verified on disk)

`POST /query` → `check_input` → **`ScopePolicy.precheck`** (new) → structured-XBRL route (`classify_intent` + R2 override → `XbrlFactIndex.lookup` →
`check_structured_numeric_output`) → else `ScopePolicy.decide` → `MinimalGenerator.answer(retrieval_filters=)` → cache → retriever → retrieval-security,
context and output guards. `classify_intent` (frozen `rules.py`) decides XBRL-vs-dense intent and the concept via `resolve_xbrl_concept`; CIK/FY for the lookup come
from `classify_intent` (gazetteer substring + `\b(19|20)\d{2}\b`, so a bare `FY2018` is not seen by it — a pre-existing limitation that safely falls to the dense route).
Before B6 the structured route bypassed all scope refusals; the dense route and XBRL shared one gazetteer.

## Changes

- **Gate 1**: `CompanyGazetteer.from_pairs` keeps every (name, cik) pair; `build_production_gazetteer` uses it instead of `{name: cik}`. Reproduced on the real local
  data: 53 normalized names (13,230 total) are shared by several CIKs; the old dict collapsed **41** exact strings to an arbitrary CIK (regression test shows the old
  gazetteer accepted `DISNEYLAND CO` with CIK 302 and the new one refuses). Shared name → `scope_company_ambiguous`, on **both** routes, even with aliases off. Results are
  order-independent (permutation test). Unique names keep their CIK (300 real names checked).
- **Gate 2** (`src/api/comparison_guard.py`, used by `ScopePolicy.precheck`): refuses with `scope_multi_value_unsupported` when the text has a comparison cue
  (compare/versus/vs/against/between…and/relative to/difference/side by side/across companies|years/both|which company/higher-than/year-over-year), when ≥2 distinct years
  appear in any role (fiscal, filing or bare — so "FY2018 filed in 2019" is refused), or when a recognised company is coordinated (and/&/or/,/vs/with) with an
  unrecognised capitalised entity ("Compare Microsoft Corp and Apple", "Microsoft Corp and Apple total assets"). `&` inside an official name (Johnson & Johnson) and
  "and its subsidiaries" are not flagged. Biased toward refusal (e.g. "What is the difference…" is refused). `ALLOW_UNSCOPED_DENSE_SEARCH` does not bypass any of this.
  The unsupported-form refusal (10-Q, 10-K/A, 8-K, 10-KT) now also applies to the XBRL route (XBRL facts are 10-K; answering a 10-Q question with a 10-K fact was misleading).
- **Gate 4**: `handle_query(..., concept_resolver=)` applies `rules_with_concept_matching` (only `no_known_concept_matched` → `xbrl_fact`, exactly one resolved concept,
  fiscal years inside `SUPPORTED_FISCAL_YEAR_MIN/MAX` = 2016–2020, which is also the truth-contract eligibility window of the lookup index). The resolved tag is the one passed to
  `XbrlFactIndex.lookup` and printed in the answer. B3's R1 is not used. Switch: `CONCEPT_MATCHING_R2` (default true; false = frozen R0, `/status` shows `concept_matching:
  frozen_rules`; default on because all gates passed — documented, `.env.example` untouched). `/status` shows `concept_matching: group3-concepts-v1`.
- Observability: `request_completed` scope label gains `structured_xbrl`, `structured_xbrl_concept_r2`.

## Evidence

- **DEV (frozen 1,932, re-run)**: R0 1,658/1,932, macro-F1 0.8871 (loaded from git HEAD, sha in results); R2 accuracy 0.9990, macro-F1 0.9870, 0 newly unsafe XBRL routes, 272/272
  repaired, 0 regressions. G1 95% CI of the macro-F1 delta [0.000, 0.161]: a development-set-informed targeted repair, **not** an established generalisation claim. These are intent
  scores; factual correctness is evidenced separately below.
- **Orchestration tests (53 + 1 local-data)**: exact tags for basic/diluted EPS and contract revenue; the 12 other registry tags unchanged with the matcher on and off; bare EPS,
  basic-and-diluted, per-share net income, net sales, revenue, contract revenue and out-of-window years never become structured facts; comparison/multi-entity/multi-year/shared-name/
  form questions never reach the XBRL index, generator or retriever; refusals never touch the retrieval cache; input guard still first; response keys unchanged; `/health` unchanged.
- **Live smoke** (real app, Qwen3 production retriever, real XBRL index, real SEC gazetteer of 13,230 names, fake provider, probe company ABBOTT LABORATORIES CIK 1800 FY2018):
  basic EPS 1.34 (USD/shares) and diluted EPS 1.33 returned via `structured_xbrl` with exactly one lookup each using the exact tag, FY2018, citation = the filing accession, value
  present among the raw `facts` candidates, no retrieval, no provider call; contract revenue $30.578B likewise; `Assets` control unchanged. Scoped dense: `cik=1800 AND fiscal_year=2019`
  results all CIK 1800/FY2019; repeat = cache hit with zero retrieves (provider still invoked once, guards still run); CIK-only works; bare EPS and basic-and-diluted fall back to the scoped
  dense route (no structured fact). Nine refusals (shared name on dense and XBRL shapes, comparison with unknown and known company, multi-year, 10-Q, unscoped, FY2025, alias not enabled)
  all returned the expected code with zero lookups, retrieves and provider calls. **Real finding**: Abbott has XBRL FY2018 facts but no FY2018 dense rows (dense years 1993–2000, 2007, 2009,
  2011, 2015, 2017, 2019); the sound filter returned zero rows and was not retried unfiltered.
- **Timings (tiny, local, descriptive only; no p95)**: understanding+precheck 4.8 ms mean (50 reps); concept resolver 0.03 ms; XBRL lookup ~0.002 ms; structured request 11–12 ms; refusals
  5.5–10 ms; scoped retrieve 46–508 ms (first call includes cold Qwen/LanceDB); app startup 24.9 s. The ~33 s unscoped scan was not run.

## Known limits

Coordination heuristic is conservative and can over-refuse (e.g. "Microsoft and Windows Server"); company coverage is still exact SEC registrant names; `FY2018` forms are invisible to
`classify_intent` so such EPS questions use the dense route; XBRL (2016–2020) and dense-index fiscal-year coverage differ per company; R2's evidence is template-generated DEV plus
developer-authored probes; narrative intents remain unvalidated; aliases need independent adjudication (above).

## Rerun

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_b6_routing_integration.py tests/test_concept_matching.py tests/test_api_metadata_routing.py -q
.\.venv\Scripts\python.exe -u scripts/evaluate_group3_concept_matching.py --run
.\.venv\Scripts\python.exe -u scripts/smoke_b6_routing_integration.py     # needs the local production index; fake provider only
```
