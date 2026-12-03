# SEC RAG — Completion Plan

Status: ACTIVE (2026-12-01). Supersedes `RECOVERY_PLAN.md`, `project_report.md`, and the Group 3
(B7*) and Group 5 (5.1*) work queues. Execution protocol: `agent_work/README.md`.

## 1. Verified starting state (measured 2026-12-01)

| Finding | Evidence |
|---|---|
| The system answers nothing. 12/12 hand-written questions were refused on the real stack (index + XBRL + Ollama). | Live probe of `src.api.service.handle_query` |
| A regex scope stack (`period_intent`, `comparison_guard`, `identity_boundary`, `calculation_intent`) refuses brands, dates, "annual report", comparisons and calculations. | Probe; 5.1x: 0/50 DEV narrative questions reach retrieval |
| **Text coverage is about 19%.** The EDGAR-CORPUS index has text for only about 19% of XBRL 10-K filers per FY 2016–2020, and 94 of the 500 largest companies for FY2019. Apple has no FY2016–2020 filings in it; Microsoft has none after FY2014. | `configs/group3_dense_coverage_inventory_v1.json` vs `data/xbrl.duckdb` |
| The XBRL route rarely fires. Concepts are matched by label substring over 15 tags, so "revenue" is classed unanswerable. | `src/router/rules.py::classify_intent` |
| Tests are green but don't test answers: 6,591 passed, 0 failed, 7 xfailed. | Portable suite |
| Live code imports 5 untracked modules, so HEAD can't reproduce the running system. About 690 dirty paths. | `git status` |

Keep: data pipeline, XBRL DuckDB and truth contract, company-disjoint DEV/TEST split, metrics
with bootstrap CIs, run logging, the primary-HTML parser (keeps tables), scoped BM25 ranking
(R@10 0.96 with known scope), FastAPI skeleton, and config hashing.

## 2. Phases

Each phase ends with an exit gate the lead verifies. Task IDs are `P<phase>-<nn>`.

| Phase | Goal | Exit gate |
|---|---|---|
| **P0 Baseline** (1 d) | Self-contained, committed snapshot | `recovery` branch + tag `pre-recovery`; portable suite green **from a clean copy of the committed files** |
| **P1 Measure** (3 d) | End-to-end evaluator plus a DEV-v2 set of about 300 questions (XBRL / derived / narrative / comparison / traps, plus about 30 human-written paraphrases); baseline recorded | One command produces answer-level scores per stage (understanding / retrieval / generation) |
| **P2 Coverage** (1–2 wk) | Fetch primary 10-K HTML for the chosen universe. Rechunk (section-aware, word-safe, about 400/64 tokens, section title prepended). Embed with Qwen3-0.6B. New index with ANN + FTS + scalar filters. Coverage table in the API. | ≥ 95% of the universe has text; scoped R@10 not worse than today; unscoped p95 < 500 ms |
| **P3 Understanding** (1 wk) | LLM structured extraction (local Ollama, JSON schema) feeding a deterministic validator: gazetteer, then SEC tickers, then aliases, then fuzzy candidates (clarify, never auto-pick); date → FY via period of report; metric → tag synonyms over an expanded registry. Delete the regex scope modules and the proposal subsystem; merge to one `/query` mode with a `clarify` outcome. | DEV-v2 scope correct ≥ 95%, wrong-scope answers ≤ 1%, wrongful refusals ≤ 5% |
| **P4 Answering** (1 wk) | Narrative: scoped hybrid, ±1 neighbour chunks, k = 8, one citation per claim, citation verification. Derived: deterministic formulas with the formula shown. Comparison: fan-out then synthesis. Pick the generator on frozen evidence. | Narrative correct ≥ 80%, citation support ≥ 90%, XBRL correct ≥ 95% |
| **P5 Guardrails** (3–4 d) | Keep only high-precision input rules; structural defences; score attacks by *outcome*. | Wrongful refusals ≤ 5%, successful attacks ≤ 2% |
| **P6 Ship** (1 wk) | Regenerate TEST and run it once via `test_access.py`; failure taxonomy; load test; README; Docker; archive gate docs and gate tests/scripts. | Final metrics with CIs; one-command local run |

## 3. Owner decisions

| # | Decision | Needed before | Recommendation |
|---|---|---|---|
| D1 | Corpus universe and years | P2 | Top ~1,000 US filers by revenue, FY2016–2020 (the XBRL truth window); extend later |
| D2 | LLM in query understanding | P3 | Yes: it proposes, deterministic code validates |
| D3 | Ticker/brand resolution; "latest year" default when disclosed in the answer | P3 | Yes to both |
| D4 | Retire the workbench-only contract and the B7*/5.1* gate tests | P3 | Yes; port the security invariants as compact tests |
| D5 | Regenerate TEST (5.1y exposure) | P6 | Yes |
| D6 | Cloud LLM budget | P4 | Local first; one cloud arm optional |
| D7 | Accept the deletion of `prompts/` (still in git history) | P0 | Yes |
