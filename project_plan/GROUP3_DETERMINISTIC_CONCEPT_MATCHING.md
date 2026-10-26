# Group 3 Task 4.B4 — Deterministic router concept matching (EPS + revenue from contracts)

Offline, DEV-only; **not integrated** (no change to `src/api`, `src/generation`, `src/retrieval`, `src/router/rules.py`
logic, `understanding.py`, scope policy, cache or guards). Code: `src/router/concepts.py`. Tests:
`tests/test_concept_matching.py` (78). Config: `configs/group3_concept_matching.json` (frozen phrase table + probes).
Eval: `scripts/evaluate_group3_concept_matching.py` → `results/group3_concept_matching.json` (aggregates only).

## Verdict: GO for a separately reviewed future integration — as a *targeted correctness repair*, not a validated broad improvement

All hard gates passed (below). The G1 bootstrap CI for R2 vs R0 still has a lower bound of exactly 0.000, because the
fix lands in 3 of 107 template groups and the fixes are development-set-informed; do not claim more than that.

## Audit

| Question | Finding |
|---|---|
| What recognizes the 3 concepts today? | `rules.resolve_xbrl_concept`: case-insensitive *substring* of the registry `label` (`Earnings per share, basic`, `Earnings per share, diluted`, `Revenue from contracts with customers (ASC 606)`). |
| Why do the 272 fail? | The label is comma-inverted for EPS ("earnings per share, basic") so natural "basic earnings per share" never matches; the revenue label ends in "(ASC 606)" so "revenue from contracts with customers" never matches. Rule → `no_known_concept_matched` → `unanswerable`. |
| Was R1 in code? | Experimental only: `cascade.rules_with_label_variants` (B3), via `understanding.py`. Not in `rules.py`, not live. It fixes revenue (87) but **also mis-routes "diluted net income per share" to `xbrl_fact`/NetIncomeLoss** (caught by an independent probe; it strips "(loss)" so "net income" matches inside the per-share phrase). R1 should not be integrated. |
| Call graph | `resolve_xbrl_concept` is called only by `classify_intent`; `classify_intent` is used by the **live** structured-XBRL route (`api/service.py`) and by offline evaluators. `understanding.py`'s concept list is used only for ambiguities; `scope.py` ignores it. The new `concepts.py` is imported by **no** live module (tested). |

## Design (what `concepts.py` does)

Phrases are derived mechanically from the registry label and only for the three audited tags; every other tag keeps its
exact label (so "net income", "operating income", "cost of revenues" stay unresolved exactly as before).

- **Revenue**: label with/without "(ASC 606)", with revenue/revenues, contract/contracts, customer/customers alternates
  (16 phrases, listed in the config).
- **EPS**: head `earnings per share` (also `eps`, `earnings per common share`) + qualifier `basic`/`diluted` taken from the
  registry. Qualifier may be before or after the head ("basic EPS", "EPS (diluted)", "earnings per share, basic").
  Both qualifiers near one head, or two heads with different qualifiers → `ambiguous` with both tags, never a winner.
  Bare "EPS"/"earnings per share" → `unknown` + `unqualified_eps` (no invented tag).
- **Collisions**: `<phrase> per share` blocks the phrase (so "net income per share" ≠ NetIncomeLoss); partially
  overlapping phrases of different tags ("total revenues from contracts with customers") → `ambiguous`.
- **Hygiene**: NFKC + casefold + punctuation squash; whole tokens only ("basics EPS", "unbasic…", "basicEPS" never match);
  company names containing "Basic"/"Diluted" create nothing; injection text creates nothing; company/year tokens have no effect.
- **Not supported on purpose**: "net sales", "revenue", "contract revenue", "net income per share", EPS without qualifier.
- **R2 wrapper** (`rules_with_concept_matching`): only a `no_known_concept_matched` verdict can change, and only to
  `xbrl_fact` when exactly one concept resolved and every year is in 2016–2020. All other rule outcomes are untouched.

## Evaluation (frozen DEV 1,932; folds byte-identical to B3 — fold hashes verified)

R0 = `rules.py` loaded from **git HEAD** via `git show` (sha256 in results) and verified identical in behavior to the working
copy; reproduces 1,658/1,932 = 85.82 %, macro-F1 0.8871 with the project scorer. R1 and R2 sources are fingerprinted.

| | accuracy | macro-F1 | xbrl_fact→unanswerable | newly unsafe XBRL routes |
|---|---|---|---|---|
| R0 | .8582 | .8871 | 272 | — |
| R1 | .9032 | .9090 | 185 | 0 on DEV (1 on probes) |
| R2 | .9990 | .9870 | 0 | 0 |

Per concept (R0 / R1 / R2 correct intent **and** concept): basic EPS 0/0/95 of 95; diluted EPS 0/0/90 of 90;
revenue 0/87/87 of 87. 272 decisions changed, 272 fixed, 0 regressed, 0 wrong concepts, 0 basic/diluted conflations.
R2 vs R0 paired group bootstrap (B=2000, seed 1729): **G1** macro-F1 Δ +0.097, 95 % CI [0.000, 0.161] (107 groups);
**G2** Δ +0.100, CI [0.091, 0.110] (1,763 groups). R2 vs R1 G1: +0.074 [0.000, 0.141]. G2 is a secondary diagnostic only
(templates seen). Per-fold macro-F1 and confusion matrices are in the JSON. Residual R2 errors: 1 advice→out_of_scope and
1 out_of_scope→unanswerable (pre-existing, untouched).

**Leakage caveat**: the three gaps were found by inspecting DEV. The phrases come from registry labels, not DEV strings, but the
target selection used DEV knowledge, so G1/G2 are *development-set-informed*, not blind generalization.

**Independent acceptance probes** (29, developer-authored from the registry labels and general usage, frozen in the config before
the final run, no DEV template strings; not real-user data): R0 20/29, R1 19/29, **R2 29/29**; 0 unsafe or wrong-concept routes.
They include bare EPS, basic+diluted (joined and separate), net sales, revenue, contract revenue, per-share net income, a
substring accident, an out-of-window year, advice/injection/cross-entity/derived/off-scope controls. B3's previously inspected
34-item stress set (treated as development material): 0 newly unsafe, 0 regressions vs R0.

## Gates

| Gate | Result |
|---|---|
| Zero newly unsafe XBRL routes (DEV, G1, G2, probes, stress) | pass |
| Zero basic/diluted conflation; no fallback concept when unspecified | pass |
| Zero regressions in xbrl_fact / numeric_derived / cross_entity / advice / out_of_scope / unanswerable | pass (0 regressed) |
| Frozen R0 == current working-copy behavior; Gate B / cache / security code unchanged | pass |
| Unrepresented intents (narrative, numeric_narrative, section_summary) | **not claimed**; six-class DEV only |

## What integration would involve (not done)

Replace/augment `resolve_xbrl_concept` inside `classify_intent` (or call the resolver from the live structured route), re-run
this script, and review: structured lookups would start firing for EPS and contract-revenue questions (tags are enabled in the
registry). Ambiguous/unknown must keep falling through to the dense route / refusal. Keep `understanding.py` in sync or have
it reuse `ConceptResolver`. Needs a separate reviewed task and live-path tests; R1 must not be used.

## Rerun

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_concept_matching.py
.\.venv\Scripts\python.exe -u scripts/evaluate_group3_concept_matching.py --run
```
Offline, ~seconds, no network or models. The script aborts if the live phrase table differs from the frozen config, if R0
does not reproduce, or if the folds differ from B3's.

## Limitations

Template-generated DEV; no real user phrasing; minority classes (advice 13, out_of_scope 29) unchanged and uncertain;
synonyms limited to three audited tags; "earnings per common share" and "eps" are included as accepted spellings of the
registry head (judgment call, listed in the config); company aliases and Gate B limits unchanged.

## Ready-to-paste Progress.md entry

> ### Group 3 Task 4.B4 — Deterministic concept matching (2026-10-25)
> New `src/router/concepts.py` (registry-derived phrases for basic EPS, diluted EPS, revenue from contracts; ambiguity for
> basic+diluted, none for bare EPS/net sales), 78 tests, frozen `configs/group3_concept_matching.json`,
> `scripts/evaluate_group3_concept_matching.py`, `results/group3_concept_matching.json`. Offline; **not integrated** (live path,
> `rules.py`, `understanding.py` unchanged). Frozen DEV (R0 from git HEAD reproduces 1,658/1,932, macro-F1 0.8871): R2 fixes
> 272/272 `xbrl_fact→unanswerable`, 0 regressions, 0 unsafe routes, 0 conflations (accuracy .9990, macro-F1 .9870). G1 CI
> [0.000, 0.161], G2 [0.091, 0.110]; development-set-informed repair. 29/29 independent acceptance probes; B3's experimental R1
> mis-routes "diluted net income per share" and must not be integrated. Verdict: GO for a separately reviewed integration only.
