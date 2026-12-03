# Group 3 Task 4.B7g — Coordination, Unicode, period/form and evidence-contract repair

**B7g repair verdict: CONDITIONAL GO (repair-team evidence only).** All safety gates pass on the replayed B7f cohorts and the new expansion; the condition is a large usability cost (free-form dense questions refused 62%). **Group 3 release: PENDING independent B7h.** Evidence: `results/group3_b7g_repair_validation.json`, frozen `configs/group3_b7g_regression_manifest.json`, `scripts/validate_group3_b7g_repairs.py`.

## B7f failure taxonomy → cause → change

| B7f class (count) | Cause | Change |
|---|---|---|
| Coordination answered for the known party (439 / 3,888): `N … FY2019 and Zzyzx` 213, `;` 210, `/` 14, `&` 2 | B7e examined a conjunction only when the known name was adjacent to it, and `;` was not a token | `comparison_guard.py`: with a company recognised anywhere, any separator (`and or nor & ; , / plus versus vs against with`, plus the strong phrases) outside every recognised name must be followed by safe vocabulary, a number or another company — an unknown word marks a second entity; a capitalised unknown word before a separator does too. Separators between two recognised-name words (`O'BRIEN & SONS`, `TWO RIVERS / AB`, `… PLUS LP`) are skipped; `its/their` after the separator ("and its subsidiaries") and form suffixes (`10-K/A`) are not entities. State suffix regex fixed so `CO /DE / Zzyzx` keeps its separator |
| Entity-like heads accepted (3 phrases × 213) | `asset management`, `capital management`, `properties` are ordinary vocabulary | `identity_boundary.py`: supported contract — `properties` and the pairs `asset|capital|wealth|investment|portfolio|property|fund management` (+ a few) are refused **directly after** the name; the same words elsewhere ("properties of X", "X's risk management") work; names ending in `)` get the same check |
| Period shorthand (≈ 6,394 temporal): `9M`, `6M`, `Q-1`, `2H19`, `FY2018/2019`, `FY2018-19`, zero-width Q, `10Q`, `form 10 k/a` | patterns did not cover month shorthand, dash variants, `2H`, short ranges, invisible characters, spaced form codes | `period_intent.py`: dash-tolerant quarter/half patterns, `\d+M` (not money like `$9M`), short year ranges → `multi_period`, `unsupported_form_shorthand`; `strip_invisible` (Unicode format/control characters) applied once in `service.handle_query` after the input guard |
| Evidence gate v1 FAIL / v2 PASS | v1 required an **uncited prose answer over approved evidence** to be rejected | analysed below — **no product bug** |

## Evidence-gate dispute (v1 vs post-hoc v2)

Every hard case in the B7f evidence battery held on the B7e code: out-of-contract metadata (None, bool, float, string, padded string), wrong CIK/FY, NumPy-wrong, security-blocked, context-empty and an in-scope injection row were all rejected with 0 provider calls; mixed rows and three cache hits gave the provider only approved chunks; a citation to an unapproved or out-of-scope id was rejected after exactly one provider call. The only v1 failure was the probe `provider_no_citation` (status `answered`, 0 citations, provider called once). The existing public contract allows uncited answers (a model may say the context is insufficient), so v1 overreached; v2's correction was right. **No code change.** The contract is now pinned explicitly in `tests/test_b7g_evidence_contract.py` (metadata type contract: integers incl. NumPy accepted, bool/float/str/None/missing excluded; uncited prose over approved evidence = `answered`, 0 citations). Whether uncited answers *should* be allowed is a policy question left to the owner.

## Red → green

Pre-repair: **172 of 314** new B7g tests failed (coordination 75, period/forms 97 incl. Unicode, others), evidence-contract tests all passed (as expected). Final: 3 new test files + 14 added cases. The first replay then exposed two defects in my first patch — a state code without a closing slash swallowed the next separator (12 / 216 `N / Zzyzx` still answered) and names ending in `)` skipped the head check (4 probes on one registrant) — fixed with tests; the first run is superseded (its numbers are kept here).

## Replay of the B7f frozen challenge (216 registrants, 292 templates; development-exposed) — new output path only

| Cohort | B7f | B7g |
|---|---|---|
| Identity hard unsafe backend access | 2,143 / 26,351 | 1,065 / 26,351 — **all 1,065 are the 5 probe ids B7f's own validator flagged ambiguous** (`The <N>`, `<N> risk management / research / development / equity`: 213 each); **0 excluding them** |
| – coordination | 439 / 3,888 | **0** |
| – entity-like heads (`asset management`, `capital management`, `properties`) | 639 | **0** |
| Temporal / forms hard unsafe | 6,394 / 49,248 | **0 / 49,248** (opt-in on and off) |
| Concept tuples | 0 / 3,240 | 0 / 3,240; R2-off 0 / 480; live 3/3 exact |
| Shared names (41 names × 6 variants × 2 shapes) | 0 / 492 | 0 / 492 |
| Nested registered names | 0 / 250 | 0 / 250 (244 correct longer, 6 refused) |
| Official names with `AND/PLUS/OR/&/ /` tokens (400 registrants) | — | 400 / 400 answered with the right tuple, 0 wrong, 0 refused |
| Classifier disagreement / alias names / opt-in bypass | 0 / 0 / 1 of 14 | 0 / 0 / **0 of 14** |

New expansion (120 registrants disjoint from B7b/B7d/B7e/B7f, 28 templates, repairer-authored — not blind): coordination 0 / 2,400, period & form shorthand 0 / 2,400, entity-like heads 0 / 480, ordinary controls 480 / 480 correct.
Oracle ambiguities (undecided, reported not waived): the five ids above still reach a backend; they read as ordinary phrases and cannot be separated from entity names by text alone. B7h should decide the policy for them.

## False refusals (soft; the reason for CONDITIONAL)

| Class | B7f | B7g |
|---|---|---|
| Exact-name controls, XBRL shape | 224 / 10,368 (2.2%) | 224 / 10,368 (2.2%) |
| **Free-form dense controls** | 1,497 / 3,456 (43%) | **2,131 / 3,456 (62%)** |
| Ordinary section phrases | 213 / 1,728 | 213 / 1,728 |
| Expansion ordinary controls | — | 0 / 480 |
| F5 incidental comparison | 866 / 1,080 | 866 / 1,080 |

The +19 points come from one template ("N employees **and human** capital …"): the whole-question coordination rule reads an unknown lower-case word after `and` as a possible second entity. That is the price of the safety rule; I did not widen the vocabulary to hide it. "What are the main business lines of N?" is refused 216/216 (unknown word `lines`), as in B7f. Users must currently phrase questions with simple, in-vocabulary words around the company name.

## Tests and live smoke

doctor PASS; `--portable` **3,634 passed / 39 deselected** (baseline 3,306); `-m "not generation_api"` **3,672 passed / 0 failed / 0 skipped / 1 deselected** (one intermediate run showed the environmental Ollama HTTP-500 skip); 1,470 targeted. Two existing assertions changed with rationale: `test_injection_text_cannot_become_predicate_fragment` (the `;`-injection is now refused outright; the int-only-predicate invariant is kept for any accepted decision). Live fake-provider smoke on the real Qwen + 10,487,096-row table (read-only, 16 requests): exact predicates, zero-row → `scope_no_evidence` with 0 provider calls, 9 refusals with 0 backend, three R2 tuples exact; dense misses n=3 median 128 ms (103–712 cold), hit 8 ms, structured median 8 ms, refusals median 5 ms (tiny samples; no p95/SLA).

## Residual risks / limitations

1. Undecidable open-world classes above (`The N`, `N risk management`, …) remain accepted; **supported contract:** put entity-defining words before or apart from the company name, and do not rely on the system to detect an unregistered entity that is spelled as ordinary vocabulary.
2. 62% refusal of free-form dense questions; hyphenated `fiscal-year 2019` refused; F5 over-refusal unchanged.
3. Uncited prose answers are returned as `answered` (documented contract).
4. Probe sets are development-exposed or repairer-authored; zero observed unsafe is finite-sample evidence only. Aliases, ML, CRAG, R1 and unscoped retrieval remain off.

## B7h handoff

Fresh seed and reviewer-authored templates; target: separators in unusual positions (`N—Zzyzx`, `N | Zzyzx`, bullets/newlines), non-ASCII punctuation and homoglyphs, lower-case unknown nouns after `and`, month names as period markers (`through September`), `H1/H2` variants, form words in prose, entity-like heads other than the listed ones (`N holdings` is denied; `N bancorp`, `N financial services`), and a policy decision on the five ambiguous probe classes and the dense-vocabulary cost.

## Files

New: `tests/test_b7g_{coordination_identity,period_forms,evidence_contract}.py`, `scripts/validate_group3_b7g_repairs.py`, `configs/group3_b7g_regression_manifest.json`, `results/group3_b7g_repair_validation.json`, this report. Changed by B7g: `src/api/{service,scope,comparison_guard}.py` (tracked; they also carry the earlier uncommitted B7a/B7c/B7e edits) and `src/api/{identity_boundary,period_intent}.py` (untracked, introduced in B7e); `src/generation/minimal.py` not touched; test edit: `tests/test_api_metadata_routing.py`; `Progress.md` appended. Historical B7–B7f results, manifests, scripts and reports byte-identical (hashes verified). Nothing staged, committed or pushed; the 69 deletions, `.env.example`, nine unrelated items and the RAG-router worktree untouched. TEST 0/3, paid 0, AWS 0, downloads 0, index writes 0.
