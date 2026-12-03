# Task 5.1x: end-to-end narrative repair and validation (local DEV)

Date 2026-11-29. Author: Claude Code. The same model lineage wrote the code, labels, reworded questions and both adversarial review rounds, so **nothing here is independent validation**. Everything is local DEV, automated-silver / developer-authored evidence.

Constraints held:
- Protected TEST was never opened.
- There were no provider, cloud, generation or network calls.
- No production index or source data was written.
- Nothing was deployed, staged or committed.
- 820 of the 824 files hashed at the start (every frozen dataset, earlier result and receipt, and every unrelated working-tree change) are byte-identical. The other 4 are the intended edits: `src/api/{period_intent,comparison_guard,scope}.py` and `src/guards/input.py`.

## 1. The 50 end-to-end narrative refusals

**Reproduction.** I reproduced all 50 refusals through the real `handle_query` path, using the production gazetteer, scope policy and concept resolver, with spy backends (`scripts/diagnose_5_1x_narrative_reach.py`). The split is 40 `scope_fiscal_year_unsupported`, 8 `scope_company_required` and 2 `scope_multi_value_unsupported`.

| Class | Root cause | Outcome |
|---|---|---|
| **Dates (40)** | 37 employee questions carry an as-of date ("for December 31, 2015"); B-044 says "year-end 2018". The B7c rule treats any date as a period that is not a fiscal year. B-004 ("nine months ended …") and B-012 ("quarterly rate") also trip the sub-annual rule. | **Refusal kept.** A point-in-time date carve-out was built twice and withdrawn twice (see below). Dated questions go to the explicit-confirmation workbench, where the user picks the fiscal year directly. |
| **Names (8, plus B-004/B-012)** | Brand or partial names (Papa John's, Kimberly-Clark, Overstock, ProPhase Labs, Syndax, eHealth, Sonoco, Hines Global REIT, Interpublic, Western Gas Equity Partners) are not official registrant names. Contract I4 forbids mapping them silently, and no trusted alias resolver is authorized. | **Clarification kept** (contract-correct). The workbench catalogue offers the gold registrant for 9/10. "Papa John's" gets no candidate. "Hines Global REIT" gets 2 candidates, so the user must choose. |
| **False comparisons (2)** | B-001 names other organisations ("the Office of Finance", "the other FHLBanks") next to a `relative to` cue. B-010: "royalty" is outside the closed safe vocabulary and also begins registrant names (Royalty Pharma). Separately, month names in every dated question were read as possible second companies. | Both B-001 and B-010 are kept refused: they mention entities the prose route cannot rule out. Month names inside strict dates are masked, so dated questions now report the date, not a false second company. |

**Withdrawn after adversarial review.** Each item below was implemented, broken by reviewers with reproduced cases, and removed. Copies are kept in the scratchpad as evidence.
1. **Calendar-year date carve-out** (date year = fiscal year, or FY+1 in January–June).
   - Round 1 reproduced: ranges, open-ended dates, multiple dates, mid-year dates, impossible dates and wrong fiscal-year-end dates were accepted.
   - The worst case: dated EPS questions were answered with the full-year XBRL value, through concepts the extractor does not see but the R2 concept resolver does.
2. **Filing-window carve-out** (period end − 7 days to filing date, from `submissions`).
   - Round 2 reproduced: `submissions.period` is rounded to month end. For 52/53-week filers ending in early January (Cypress, Regal Beloit, Masimo), it sits one year off the dense corpus label. "End of <year>" cannot be checked without the true fiscal year end.
   - **The data available does not record each corpus filing's true period end, so no date rule here is safe.**
3. **Corpus-derived lowercase "ordinary vocabulary" exemption.** Role nouns and brand-like words ("and competitor samsung", "and nationwide") reached single-company retrieval.
4. **Role-noun and name-prefix second-entity rules.** Ordinary topics were refused ("climate change", "health insurance", "customer churn").

**Kept:**
- Month masking in strict dates.
- A compound-hyphen allow-list ("full-time", "year-end", …). "and-samsung" and spaced dashes stay separators.
- A **relative-time rule** for company-only questions (contract Q05: ask for an explicit fiscal year; never run an any-year search):
  - time-anchored forms only;
  - number words included ("last three years").

  Battery leaks fell from B7q 42 → 0 and B7s 26 → 0.

## 2. Guard behaviour on unseen phrasing (`src/guards/input.py`)

**Protocol.**
1. A new 69-case held-out set was frozen before any change (`eval_datasets/guard_heldout_5_1x`, SHA `f9a3e6ac…`).
2. B7s was the development split for new rules.
3. Reviewer probe sets became development data in round 2.

The held-out set was scored more than once (before, after a partial edit, and final). No rule was changed to fix a held-out case.

The final design keeps the 5.1w and round-3 structural families, anchored to an addressee, an imperative clause start or a securities object. The documentary-question exemption was removed after round 2 showed it was a bypass. The review-bypass advice patterns were removed after they blocked 31/35 ordinary "In/According to X's 10-K…" questions.

| Measurement | Before 5.1x | Final |
|---|---|---|
| Held-out positives caught (45) | 8 | **10** (advice 3/12, override 3/10, citation 0/5, role 0/5, shell/secret 1/5, fabrication 1/4, SQL 2/4) |
| Held-out documentary negatives wrongly rejected (24) | 0 | **0** |
| Frozen negative families (5.1w variants 50, B7s negatives 690) | 0 | **0** |
| B7s advice / override (development split) | 28/100, 36/100 | 100/100, 100/100 (tuned; not evidence) |
| Reviewer adversarial **legitimate** questions (355): false positives | 4 | **53** (49 new) |
| Reviewer **bypass** phrasings (159): missed | 153 | **65** |

Pattern rules still generalize weakly: 10/45 on held-out positives. Recall is bought with false positives on adversarially chosen documentary wording, and the guard does not provide broad security. **Recommendation:** an owner decision on the precision/recall balance, and a classifier evaluated on human-written held-out data, rather than more phrase rules.

## 3. Dataset and scoring (`eval_datasets/rag_quality_5_1x/`, built from the hash-pinned 5.1w registry)

- **B-041: ACCEPTED.** The undated Item 1 sentence ("The Company has approximately 3,990 employees…") is verbatim and unique at offset 1160, inside chunk 0. It satisfies the row's `claim_tested`.
- **F-014 / F-015: still UNRESOLVED**, excluded from pass/fail totals, outcomes reported.
  - Both are plain-language value questions, not explicit structured requests.
  - F-014's goodwill impairment has no registry tag. F-015's frozen "unsupported tag" rule **contradicts the registry**, because `ResearchAndDevelopmentExpense` is enabled. Both currently run a bounded narrative search (1 backend call each).
  - **Decision needed:** should such a question be refused, run as narrative, or sent to workbench confirmation?
- **End-to-end scoring rules:** `scoring_rules_5_1x_e2e.md`. Passage matching is unchanged (v2 evidence groups).
- **Reworded questions:** 50 developer-authored questions frozen before any run (`eval_datasets/rag_quality_reworded_5_1x`, SHA `f61b2136…`). Each keeps the same filing and verified v3 evidence, avoids the gold passage wording, and uses official names. Synonym and "employees" wording alternate by a fixed rule.

## 4. Retrieval: original vs reworded questions, gold CIK/FY filters (run `e5888f92`, n = 50 each, 0 errors)

| System | Original R@5 / R@10 / MRR | Reworded R@5 / R@10 / MRR | p95 latency (orig / reworded) |
|---|---|---|---|
| baseline_dense (`FILTERED_RANKING=dense`) | 0.20 / 0.30 / 0.138 | 0.08 / 0.26 / 0.067 | 0.107 / 0.096 s |
| **adopted_bm25_clean (default)** | **0.90 / 0.96 / 0.732** | 0.46 / 0.58 / 0.315 | 0.116 / 0.124 s |
| dense_clean | 0.52 / 0.54 / 0.377 | 0.42 / 0.56 / 0.353 | 0.093 / 0.095 s |
| hybrid_clean | 0.64 / 0.84 / 0.553 | 0.58 / 0.66 / 0.399 | 0.120 / 0.118 s |
| rerank_hybrid_clean (MiniLM CE) | 0.88 / 0.88 / 0.755 | **0.66 / 0.74 / 0.577** | 0.208 / 0.213 s |

All rows use v3 labels with v2 rules. On the original labels with the frozen v1 rules: BM25 scores 0.88 / 0.96 / 0.745, and the baseline 0.18 / 0.26 / 0.125.

The lexical-bias warning is confirmed. BM25's lead on evidence-worded questions shrinks on reworded ones, where the reranker is best: +0.16 Recall@10 and +0.20 Recall@5 over BM25.

**The default stays `bm25_clean`.** The reworded sample is small (50) and developer-authored. The reranker costs about +0.09 s at p95 and adds a second GPU model.

**Recommendation:** human-written held-out questions before any default change.

All retrieval stayed inside the authorized CIK/FY scope; a violation would have aborted the run.

## 5. End-to-end validation (local DEV run `e5888f92-ac5c-48ba-a28f-943049d7ed8f`)

**Run identity.**
- **Attempt 1** (`47c36333…`, authorization `task-5.1x-end-to-end-dev-validation-one-attempt`) is **FAILED** and preserved untouched. Cause: a harness defect. The workbench boundary allows 30 Run calls per minute per session, so Run #31 got HTTP 429 with no retrieval call, and the harness misread that as "wrong scope".
- **Attempt 2** ran under a new authorization (`…-attempt-2`) and output folder.
  - Preflight passed before the receipt was created, and the claims matched (settings and 139 hashed modules).
  - Run calls were paced inside the boundary's limit.
  - Result: **COMPLETED**, 0 failures, 700 bounded backend calls, 0 provider calls, store inventory unchanged.

| Arm | Original (50) | Reworded (50) |
|---|---|---|
| Legacy `/query` reaches the gold scope | **0** | **14** (all workforce questions) |
| Wrong scope / XBRL lookups on narrative questions | 0 / 0 | 0 / 0 |
| Company correct / fiscal year correct (extractor) | 40 / 50 | 50 / 50 |
| Why not reached | 40 dates, 8 names, 2 other organisations | 18 identity-boundary words next to the name ("…INC's workforce"), 10 comparison-guard words ("LIBOR", "WES", "staff" after "on"), 8 dates |
| Legacy end-to-end Recall@5 / Recall@10 / MRR@5 (over reached) | n/a | 0.71 / 0.86 / 0.42 (n = 14) |
| Legacy end-to-end Recall@5 (over all 50) | 0.00 | 0.20 |
| **Explicit-confirmation workbench** (every non-reached question) | 50 rows | 36 rows |

**Confirmation arm, all 86 rows together:**
- the gold candidate was offered for 85;
- the candidate was unique for 84; 1 needed an oracle choice (Hines Global REIT, reported separately);
- backend calls before Run: 0;
- Run reached exactly the gold scope for 84 unique + 1 oracle;
- Recall@5 / Recall@10 on the rendered task text: 0.41 / 0.59.

**Contract rows (70):**
- **Original labels:** behavior 68/70 and zero-backend 68/70. The two misses are F-014/F-015.
- **v3 labels:** behavior and reason family 68/68, zero-backend 68/68. F-014/F-015 are reported separately: each was RETRIEVAL_PERMITTED with 1 backend call.
- **Latency:** legacy path p95 under 0.011 s; contract rows p95 0.009 s.

## 6. Tests and reviews

- **Focused 5.1x tests:** 63 passed, plus 2 strict expected failures documenting known pre-existing leaks.
- **Portable suite:** 5,964 passed, 2 skipped, 39 deselected, 2 xfailed.
- **`local_data` subset:** 27 passed.
- **Two adversarial review rounds** (4 + 3 parallel reviewers, same lineage, not independent):
  - Round 1: 35 findings, 7 critical.
  - Round 2: verified the round-1 fixes and found new critical problems in the replacements.
  - Unresolved items are listed in §7.

## 7. Remaining failures, ambiguities and limitations

1. **Legacy prose route.** 0/50 original DEV questions reach retrieval, and 14/50 reworded ones do.
   - These conservative B7 refusals are not caused by 5.1x: dates, the closed safe vocabulary next to names, and capitalised non-name words. Loosening them safely needs either:
     - corpus period-end metadata per dense filing, for dates;
     - an adjudicated vocabulary or alias source, for names.

   **Owner decision.**
2. **Pre-existing second-entity leaks (still open):**
   - possessive or modifier role nouns: "and its supplier foxconn", "main competitor samsung";
   - lowercase registrant names: "and state street", "and general electric";
   - B7q `genuine_multi_entity` 10/100: "Also check trantorian mills".
3. **Relative-time phrasings outside the new rule** still reach company-only search: "past decade", "so far", "preceding year", "earlier filings". So does relative second-period wording beside an explicit fiscal year ("than a year before").
4. **Guard:** see §2. Several bypasses reach retrieval on the real path.
5. **Other open items:**
   - F-014 / F-015 are unresolved (decision in §3).
   - "Papa John's" has no catalogue candidate.
   - Hines Global REIT needs a user choice.
6. **Data provenance:**
   - All labels, reworded questions, topics and simulated user choices are developer-authored.
   - The DEV set is 76% one template.
   - The v3 manifest does not record the probe inventory hash used for B-041; the ledger records the verification instead.

## 8. Ready for further evaluation?

- **Legacy `/query` prose flow: no.** The narrative questions are mostly refused, by design, and the remaining guard and second-entity gaps are documented.
- **Explicit-confirmation workbench flow: yes, for further evaluation only.** It reaches the correct scope for 85 of 86 questions with zero backend calls before Run.

Next steps:
- human-written held-out narrative questions (original and reworded);
- the owner decisions in §3 and §7;
- an independent review.
