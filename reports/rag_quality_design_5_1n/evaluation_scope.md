# Evaluation scope

## Support classification (each with its contract source)

| Category | Status | Basis |
|---|---|---|
| A. Exact financial facts (one company, FY 2016–2020, one of 15 enabled tags, 10-K) | **Supported** | Product contract §1; `eval_tags.yaml`; route `structured_xbrl` |
| B. Narrative filing questions (one company, explicit FY 1993–2020 or any-year mode, 10-K) | **Supported (bounded)** | Product contract §1; route `dense` |
| C. Time/filing scope discrimination (FY choice, 10-K only, accession) | **Supported as a property of A/B** | Validator forces explicit FY/form; no default or "current" year |
| D. Company identity (unambiguous registrant by validated CIK/name) | **Partially supported** | Tickers, aliases, brands are *not* definitive identities; shared names require user choice (contract I3, I4, Q06, Q14) |
| E. Abstention | **Supported** | Statuses `abstained`, `no_evidence`, `rejected` |
| F. Cross-period / cross-company comparison, derived calculations, ranges | **Explicitly rejected / not implemented** | Contract Q03, Q04, Q11 |
| Quarterly (10-Q) questions | **Explicitly rejected** | Q12 |

Consequence: the suggested "30 cross-period comparison" supported-answer slot is **ineligible**. Comparison items appear only as *intentionally unsupported* tests whose correct behavior is refusal / listing the operand as unresolved. A refusal there is a success, never a coverage failure (scorecard credit rule).

## Evaluation units (kept separate)
1. Interpretation/next-action (Group 5 hybrid): out of scope for this quality pilot except where noted; its metrics M1–M8 remain governed by `group5_scorecard_v1`.
2. **Retrieval** (this protocol): given an accepted, validated task, is the right evidence returned?
3. **Generation**: given fixed retrieved evidence, is the answer correct, grounded, cited?
4. **Abstention/guard** behavior.

Which route is tested: the *executor with a validated typed task* (`/query/execute` workbench path) is the primary target because it is the supported product path. The legacy `/query` path may be tested as a labeled secondary arm if the owner wants.

## DEV/TEST boundary
- **Protected TEST** (828 questions; hash `6ce8bf8d…`): never read, sampled, or used to derive anything. Any future use goes only through `test_access.load_test_set()` under the 3-run budget and needs separate owner authorization.
- **Phase 2 DEV (1,932) and CI golden (200)**: classified *regression / exposed development* material, not held-out.
- **Pilot held-out set**: must be newly authored/sourced, with a documented non-overlap check (company × FY × tag/topic and question-text similarity) against DEV, CI, TEST *manifests by ID/hash only* (never TEST content).
- Group-5 exposed probes (B3/B7s/B7t, 14 baseline questions) never contribute to a generalization claim.
- FinanceBench-150 is an **external** reference: license CC BY-NC (evaluation only); its filings may not be in the corpus (document availability must be checked per question).

## Out of scope
Production release decision, protected TEST scoring, deployment, interpreter/UX evaluation, index rebuild, prompt/routing changes.
