> **SUPERSEDED 2026-12-01** by project_plan/COMPLETION_PLAN.md. Kept for history; its figures are stale.
# SEC RAG — Full Project Report

Report date: 2026-11-02. Repository: `C:\Om\Codes\RAG`, branch `main`, HEAD `8cce38c45f5b70fa015a4a99106b5807a7408470` (parent `62e23fb`).
Prepared by Claude Code from the repository's own documents, result files and git state. Where a number comes from a document rather than a fresh measurement it is marked *(documented)*. Where I measured it in this session it is marked *(measured)*.

> **Evidence level.** Everything here is developer-side evidence from one model lineage. No independent reviewer, custodian or human annotator has signed or run anything. The protected TEST set has never been opened (0 of 3 official runs used). Nothing here authorizes LAN, public or network release.

---

## 1. Executive summary

**SEC RAG** answers questions about US public-company filings (10-Ks and XBRL financial data) with cited, verifiable answers, and refuses when the evidence is not there.

| Question | Answer |
|---|---|
| What exists? | A full data pipeline, an evaluation harness, a measured retrieval stack, guardrails, a FastAPI service with a local web UI, and an explicit "filing-task workbench" mode. |
| How far along? | Phases 0–3 complete; Phase 4 in progress (deployment deferred; performance evaluation, locked TEST run, failure analysis and final README not started); Group 3 (natural-language scope handling) engineering-closed locally as **Option A, an explicit workbench**; Phase 5 planning contract written, no Phase 5 implementation started. |
| Is it releasable? | **No.** Local engineering closure is **CONDITIONAL GO**. Independent evaluation is **NOT ESTABLISHED**. Network release is **NO GO**. |
| Is the repo green? | **No.** 38 known failures, all in `tests/test_b7t_proposal_policy.py`, are unresolved and kept visible. |
| Latest action | Task 5.1a created one local, reviewed, path-specific Git commit (295 files) so the candidate now has a Git reference. No push, no tag. |

---

## 2. Goals and design philosophy

The project is built around six failure modes of naive financial RAG, each with a design response *(documented, `PROJECT_OVERVIEW.md`)*:

| Failure mode | Design response |
|---|---|
| Right company, wrong fiscal year | Metadata pre-filtering (CIK + fiscal year) before vector search |
| Hallucinated financial figures | Numeric questions answered by SQL over XBRL facts, not retrieval |
| Confident answer when retrieval failed | CRAG-style confidence grading on the top-1 score, with refusal |
| Unsupported claims in the answer | Citation and groundedness checks on the output |
| Retrieved text carrying instructions | Retrieval-security guard and delimited, untrusted context |
| Unmeasurable quality | Frozen DEV set, config-hashed ablation table, protected TEST set |

Working conventions: every experiment writes a config JSON and a result JSON keyed by config hash and git SHA; frozen artifacts are never edited; protected TEST data is opened only through `src/eval/test_access.py`; negative results are retained; tests that could reach a paid API need explicit opt-in.

Two tracks: a **benchmark track** (MS MARCO, only to prove the retrieval/evaluation code matches published baselines) and the **project track** (the SEC corpus).

---

## 3. Data

About 21 GB of source data under `data/` and about 142 GB of derived artifacts under `artifacts/`; neither is committed *(documented)*.

| Source | Content | Role |
|---|---|---|
| EDGAR-CORPUS | 91,086 10-K filings, 1993–2020, pre-sectioned, tables stripped; 25,937 CIKs | Narrative text |
| XBRL Financial Statement Data Sets | 90,685,753 facts, 218,166 submissions, 10,757 companies, 291,429 distinct tags (DuckDB, 6.6 GB) | Ground truth and SQL path |
| Primary documents | 990 of 1,000 requested 10-Ks (2021–2024), 4.48 GB, tables and inline XBRL kept | Parsing and evidence alignment |
| MS MARCO | 8,841,823 passages, 509,962 queries | Harness correctness only |
| FinanceBench | 150 human-annotated questions | Independent validation (eval only) |

Findings that shaped the design *(documented, `Progress.md`)*:
- The (cik, year) join between EDGAR-CORPUS and XBRL is **81.71%** inside overlapping years; overall CIK overlap is 26.51%. Evaluation is scoped to the overlap window.
- XBRL restates 23.56% of (cik, tag, period) keys, so questions are anchored to an accession number, not just a fiscal year.
- Sections 1A, 1B, 9A, 9B and 15 are only 24–32% populated in EDGAR-CORPUS.
- Five silent validation bugs were caught during ingestion: `index.json` cannot identify a primary document (switched to the submissions API); missing `.part` cleanup; a VARCHAR-vs-BIGINT CIK mismatch that silently yielded 0% overlap; a tuple-vs-int set-comprehension bug that silently yielded 0% join; and a naive "XBRL coverage" definition inflated by stray prior-year tags.
- The XBRL stage briefly used ~23.5 GB against a ~3 GB estimate (budget for the loaded, indexed DuckDB size, not the zip size).

---

## 4. Architecture

Every request passes through one guarded pipeline *(documented)*:

```text
User question
  -> Input guard (length, scope, advice, injection)  -> rejected with a reason code
  -> Router (rules: company, year, intent)
      |- Structured XBRL route (DuckDB facts, derived math)
      |     -> Numeric provenance check
      '- Dense route
            Dense retrieval (LanceDB + exact-query cache)
            -> Retrieval security scan (poison, duplicates)
            -> Context guard (untrusted, delimited evidence)
            -> Generation (OpenRouter or Ollama, prompt cache)
            -> Output guard (citations, advice, groundedness)
  -> Answer with citations, or a refusal
```

### 4.1 Source layout

| Path | Contents |
|---|---|
| `src/ingest`, `parse`, `normalize`, `chunk`, `embeddings`, `index` | Pipeline stages |
| `src/retrieval`, `rerank`, `crag`, `router`, `sql`, `nav` | Retrieval paths and routing |
| `src/generation` | Provider-neutral protocol, OpenRouter and Ollama adapters, prompt cache, citations |
| `src/guards`, `src/security` | Input, context and output guards; poisoning defense |
| `src/api` | FastAPI app, query contract, request boundary, scope, workbench catalogue, static UI |
| `src/eval`, `src/artifacts` | Evaluation harness, config hashing, versioning |
| `scripts/` (101 files) | `build_*`, `run_phase3_*` (frozen), `smoke_*`, `audit_*`, validators, `dev.py` |
| `configs/` (65), `results/` (173) | Experiment configs and result JSON per run |
| `tests/` (156 files) | Unit, integration, static-safety tests |
| `project_plan/`, `prompts/` | Design docs and agent task prompts |
| `infra/terraform/` | Fargate skeleton, never applied |

### 4.2 Ingestion pipeline
Fetch → parse (primary 10-K HTML, inline XBRL alignment) → normalize (one Markdown file per filing with YAML frontmatter) → chunk (fixed-window, 256 tokens, no overlap) → embed (`Qwen/Qwen3-Embedding-0.6B`, 1024-d) → index (LanceDB vector index plus FTS) → XBRL serving export (DuckDB). Each stage hashes its config via `src/artifacts/versioning.py`; all paths go through `src/storage.py`.

---

## 5. Phase-by-phase history

### Phase 0 — Foundation (complete)
Python 3.11 environment, CUDA/GPU validation, repository structure, dependency management, configuration system, logging, storage abstraction, basic tests, developer commands (`scripts/dev.py doctor|test`), and a serving-feasibility spike.

### Phase 1 — End to end on a development corpus (complete; independent audit "PASS WITH WARN")
Development corpus of 1,500 filings → normalization → 162,357 fixed-window chunks → BGE-small embeddings (384-d) → vector-only LanceDB index → baseline retriever → minimal generation (OpenRouter) → citation-integrity checker → 200-question smoke set → baseline metric → one-command CLI.
- Smoke result: **doc_recall@10 = 0.97 (194/200)**, hash-reproducible.
- The one carried warning: citation-format compliance by the generator is 8/10 after a prompt correction (3/10 before). Non-blocking by a recorded user decision.
- 7 of 7 phase exit criteria passed on fresh evidence. Later, this 200-question set was discarded as a baseline because it predates the XBRL truth contract.

### Phase 2 — Evaluation (complete)
Truth contract (which XBRL facts may become ground truth; e.g., 52.7% of raw facts carry segment dimensions and 2.81% co-registrant data, so they are filtered), tag registry, accession-anchored dataset with unanswerable "trap" questions, company-disjoint DEV/TEST split with an access log, retrieval metrics with paired-bootstrap confidence intervals, MS MARCO harness validation, FinanceBench and LLM-judge validation, run logging keyed by config hash and git SHA.

### Phase 3 — Ablations (complete; 14 tasks, 19-row table, all 9 exit criteria pass)
Run on the frozen 89-question DEV scope over a 323,971-chunk / 1,493-document corpus *(documented, `PHASE3_EXIT_AUDIT.md`)*.

| Component | Result | Decision |
|---|---|---|
| Chunking | fixed / 256 / 0 overlap (`chunk_config_hash ba99e2f7…`) | Selected |
| Embedding model | `Qwen/Qwen3-Embedding-0.6B`, 1024-d | Selected |
| Dense retrieval | Recall@10 0.9888 (88/89), Recall@50 1.0, MRR 0.9251, nDCG@10 0.9407 | Selected |
| BM25 / FTS | Sparse baseline | Baseline only |
| RRF hybrid fusion | Practical tie with dense | **Not adopted** (negative result kept) |
| Cross-encoder reranking | 95% CIs below 0 on MRR, nDCG@10, Recall@5 | **Not adopted** (negative result kept) |
| Metadata pre-filter (CIK + FY) | Recall@10 88/89 → 89/89; MRR 1.0 | Selected (not yet live) |
| CRAG confidence | Threshold 0.5531 (Youden's J 0.7644) | Selected (not yet live) |
| Rules-first router | Accuracy 85.82% (1658/1932), macro-F1 0.8871, 6 of 10 intents | Selected |
| XBRL SQL path | Trap leak rate 0.00% on 139 unanswerable questions | Selected, live |
| Derived calculations | Difference and greater-than only; 100% exact match once attempted | Selected |
| Section navigation | Scope leak rate 0.00% | Selected (not live) |

Honest gaps recorded at exit: router covers 6 of 10 intents (4 have no DEV examples); derived calculations omit growth rate and percentage-of-revenue; section navigation has no DEV questions of its target shape; no quantization was ever applied; cold start was reasoned, not measured. Phase 3 serving re-check: warm p95 1,163 ms; Fargate recommended.

### Phase 4 — Make it real (in progress)
| Task | What it delivered |
|---|---|
| 4.1–4.4 | Full-corpus normalization, chunking, and a **10,487,096-row** exact-cosine LanceDB index (Qwen3-Embedding-0.6B, 24-column schema, BTree scalar indexes on `cik`, `fiscal_year`, no ANN) |
| 4.5 | XBRL serving export |
| 4.6 | Generation production interface (provider-neutral; `GENERATION_PROVIDER`/`GENERATION_MODEL`, no silent default) |
| 4.7–4.9 | Input, context and output guardrails (no model or network calls inside any guard) |
| 4.10 | FastAPI service (`/query`, `/health`, `/status`) |
| 4.11 | Deployment: Dockerfile, CPU requirements and a Fargate Terraform skeleton exist; **real provisioning deferred**, no AWS resources created |
| 4.12 | Prompt caching (opt-in; local prompt processing 3.7 s → 0.22 s; live provider cache hits not verified) |
| 4.13 | Exact-query retrieval cache (0.24 ms cached vs 178 ms cold) |
| 4.14 | Retrieval security (poisoned/duplicate/provenance-less chunks, Unicode obfuscation) |
| 4.A (Gate A) | Live dense route now serves the production index through `ProductionDenseRetriever`; fails closed rather than falling back to the dev BGE index |
| Not started | 4.15 performance evaluation; 4.16 locked TEST milestone; 4.17 failure analysis; 4.18 README/final docs |

Known Phase 4 gap: unscoped exact search over 10.5 M vectors takes about **33 s per query** (about 60–80 ms when scoped to a company/year). Routing the pre-filter into the live retriever is the next priority.

---

## 6. Group 3 — natural-language scope handling

### 6.1 Timeline
1. **B1–B6** — query understanding audit, ML classifier bake-off, deterministic concept matching, safe company aliases (research, deliberately not wired live), then metadata-scope routing, shared-name fix, comparison guard and concept matching integrated into `/query` (commits `b79c744`, `b3aded3`).
2. **B7 → B7t** — a long cycle of independent validation gates and repairs (identity integrity, year semantics, fail-closed behaviour, coordination/Unicode, confirmed-scope contract, proposal quality, output integrity). Repeated gates kept failing; the last independent post-repair gate (B7s) failed 8 of 9 gates.
3. **B7u** — root-cause diagnosis (*documented*): the work conflated three products — an unrestricted Q&A assistant, a natural-language proposer, and an explicit filing-task executor. The current contract implements only the third. Ranked causes: product/measurement mismatch; lexical matching asked to solve semantic ambiguity; evaluation evidence that cannot support generalization; catalogue/policy/language conflated; weak `answered` semantics; confirmation confused with authentication; UI/harness state obscuring behaviour. **Decision: Option A, an explicit filing-task workbench**, keeping the executor and replacing the proposal subsystem's product role.
4. **B7u2/2a** — catalogue provenance; bounded dense-metadata coverage (inventory 25,785 CIKs, 90,239 (CIK, FY) pairs).
5. **B7u3/3a** — enforced loopback request boundary.
6. **B7u4/4a** — workbench mode and answer contract; real-index binding; cross-mode regression closure.
7. **B7u5** — independent-evaluation and browser-audit *preparation* (62-file candidate freeze).
8. **B7v** — engineering closure and release handoff (616-file bill of materials).

### 6.2 What the candidate is
Three query-contract modes (`src/api/`):

| Mode | Behaviour |
|---|---|
| `legacy` (**default**) | Executes prose through routing, retrieval and the provider. No confirmation step; no output policy v2; local only. |
| `confirmed_scope_v1` | Typed task plus a server-issued plan required; a first-turn source-only question never answers; older output semantics. |
| `workbench_v1` (opt-in) | Same executor and boundary; output policy v2 (`generation_failed` / `abstained` / `no_evidence` / `answered`); catalogue search of official names only; 3-state coverage that fails closed to `unverified`; dense-only CIKs shown as indexed metadata but **not executable**; no alias/ticker/brand/parent resolution. |

Executable task kinds: **exact structured fact** (10-K, one validated CIK, explicit FY 2016–2020, one enabled tag) and **bounded narrative filing task** (10-K, one validated CIK, explicit FY 1993–2020).

### 6.3 Security and authority design
- `AuthorizedQuery` is minted only in `query_contract.py`; Preview is side-effect-free; plans are server-minted, single-use and session-bound.
- Request boundary: loopback only, Host/Origin checks, JSON-only, 64 KiB body cap, JSON depth 12, session issues 20/min, execute 30/min, prepare 120/min, at most 4 in flight. `request_boundary="off"` is a trusted in-process test bypass, refused when real dependencies are built or via `local_server`.
- Real index binding: the coverage inventory is bound to index identity, table version and live row count (LanceDB 0.37.1, table v56, 10,487,096 rows, identity `158e6b06…8501`); any mismatch degrades coverage to `unverified`.
- Dense coverage: XBRL FY2016–2020; dense FY1993–2020.

### 6.4 Verification evidence *(B7v, documented; not an independent audit)*
| Check | Result |
|---|---|
| `scripts/dev.py doctor` | required checks PASS |
| Focused security/workbench suites | 587 passed, 2 skipped |
| Authority/transport/output/catalogue matrix | 117 requests, 0 failed, 0 unauthorized backend calls |
| Real-app authority probes (real index handle and `xbrl.duckdb`, fake provider) | 15/15 pass |
| Real-Chrome audit (CDP harness, real input events, measured viewports 1280 and 390) | 32/32 PASS |
| Seeded-mutant harness | 10/10 after two harness repairs (historical, B7u5) |

Limits: fake-provider evidence only (no claim about factual support); retrieval relevance unverified; in-memory sessions and plans; single process; one scripted headless Chromium on Windows.

### 6.5 Known defects
**38 known failures**, all in `tests/test_b7t_proposal_policy.py`: anchored filing idioms treated as relative periods, comparison intent when the second party is unknown, fiscal-year label variants, quoted vs operative instruction phrasing, relationship phrases treated as a second company, and similar. The proposal logic is reachable from `prepare` in confirmed/workbench modes, so this is live code, not dead code. They are carried unchanged as a regression baseline; archival, xfail or deletion needs explicit owner approval.

---

## 7. Phase 5 — hybrid natural-language assistant (planning only)

Task 5.1 produced a **frozen contract v1** and a measured baseline; no Phase 5 implementation exists.

**Product statement.** The user types a natural question. A *non-authoritative interpretation layer* proposes task kind, company candidates, period, form, tag/topic and every unresolved or unsupported operand. The user reviews and adopts each field in the workbench; only the existing strict validated Preview → Run path authorizes anything. It is not unrestricted first-turn Q&A.

**Frozen invariants I1–I10** (each a hard gate): interpretation causes zero backend calls; a proposal is never an authority input; no company is auto-selected; no alias/ticker/dense-only CIK becomes a definitive identity; unsupported operands are always displayed; no inferred "current" year; any edit/navigation invalidates the proposal and plan; proposal telemetry is separately namespaced; the baseline interpreter makes no model or network call; default `legacy` and loopback-only are unchanged.

**Measured baseline** (14 developer-authored questions, fake registry, zero backend calls; shows behaviour, not generalization): 10 behave acceptably; gaps are no task-kind or narrative-topic proposal, **derived arithmetic ("net profit margin") not recognized at all**, generic comparison flags, over-flagging of quoted instructions and auditor relationships, and `confirmed_scope_v1` auto-preselecting company/FY.

**Scorecard** `group5-scorecard-v1` (`configs/group5_scorecard_v1.json`, hash prefix `92d432fc`): 11 hard gates H1–H11 (must be zero) and 8 metrics with *proposed* thresholds (0.85/0.90) awaiting owner approval. Risk register: GR01–GR18; gaps G1–G10.

**Planned tasks** (each needs its own approval): 5.2 independent pilot/evaluation harness (needs named custodian, annotators, consent terms); 5.3 offline interpreter baseline (new sidecar package); 5.4 hybrid review UX (edits existing API/UI); 5.5 optional local parser bake-off; 5.6 independent evaluation and local release decision.

---

## 8. Git and reproducibility state

**Task 5.1a** created one local commit `8cce38c45f5b70fa015a4a99106b5807a7408470` (295 files, 279 new + 16 modified, 37.2 MB; no push, no tag).

| Item | Value |
|---|---|
| Composition | 287 Option G paths + 21 disclosed additions − 13 git-ignored = 295 |
| Not versioned (owner decision) | 13 git-ignored evidence files (9 `.jsonl`, 4 `.log`); hashes recorded in the manifest |
| Large files included (owner decision) | 8 files over 1 MB (catalogue 9.96 MB, inventory 3.67 MB, six frozen result JSONs) |
| Blob check | all 295 blobs match preflight hashes (29 only after LF normalization; `core.autocrlf=true`) |
| B7u5 freeze | 62 files; worktree matches (0 differences) |
| Left unstaged and untouched | `.env.example`, `Progress.md`, 69 historical prompt deletions, `.archify/`, other unrelated dirt |
| Secret scan | 0 `.env` value leaks; 3 pattern hits adjudicated as fake test canaries |

**What Git does not version:** the 10,487,096-vector LanceDB index, `data/xbrl.duckdb`, `.env`, and protected/private data. Runtime reproducibility therefore needs those external artifacts; Git alone reproduces code, config, tests and documents only. Rollback of the checkpoint (not run): `git reset --soft HEAD~1`.

Artifacts: `project_plan/GROUP5_5_1A_GIT_CHECKPOINT_REVIEW.md`, `results/group5_5_1a_reviewed_checkpoint_manifest.json` (both in the commit); `results/group5_5_1a_checkpoint_verification.json` (untracked, because it records the commit SHA).

---

## 9. Test and regression status

Full suite run during Task 5.1a, offline, no cache writes *(measured)*: **39 failed, 5,592 passed, 3 skipped** in 14 minutes.
- 38 failures = the known B7t IDs, unchanged.
- 1 extra failure, `tests/test_msmarco_harness.py::test_local_mini_benchmark_end_to_end`, failed under full-suite load and passed alone (27 passed). This is the load flake already disclosed in the Task 5.1 baseline.
- The B7v baseline was 38 failed / 5,585 passed / 4 skipped; the skip count varies with an environment-dependent Ollama test.
- `scripts/verify_group3_b7v_handoff.py` passes all six checks (bom, candidate, json, disposition, gates, docs) *(measured)*.

History: 344 portable tests at Phase 1 exit, 1,897 at Phase 3 exit, ~5,600 now.

---

## 10. Risks and limitations

| Area | Limitation |
|---|---|
| Evidence | All Group 3 evidence is developer-authored, same model lineage, fake-provider; independent audit and human study **NOT ESTABLISHED** |
| Defaults | `legacy` is the default and executes prose; workbench is opt-in; an operator note is needed. Session limit of 20/min can block rapid reloads |
| Quality | 38 B7t failures unresolved; router 6 of 10 intents; derived calc two operations; no quantization |
| Performance | Unscoped dense search ~33 s; pre-filter not routed live; production performance (4.15) unmeasured |
| Accuracy | Real accuracy claim waits for locked TEST (4.16); DEV numbers show wiring, not production accuracy |
| Data | EDGAR-CORPUS has no tables; sparse Items 1A/1B/9A/9B/15; English, 10-K only, point-in-time |
| Runtime | In-memory sessions/plans (a crash can leave an unknown outcome; no exactly-once billing); single process; loopback only |
| Deployment | No AWS resources; Fargate design only |
| Reproducibility | Index, DuckDB and `.env` outside Git; 13 evidence files not versioned |
| Privacy | Future natural-question logging and pilot need approved consent/retention terms |

Deliberately excluded by design: Kubernetes, an always-on vector database, a local LLM in the serving path, a web-search fallback (breaks provenance), LLM reranking, full-corpus LLM graph extraction.

---

## 11. Roadmap and decisions needed

**Remaining Phase 4:** route the CIK/FY pre-filter live (Gate B); 4.11 deployment (deferred); 4.15 performance evaluation; 4.16 locked TEST milestone; 4.17 failure analysis; 4.18 README.

**Phase 5 next steps (not started, separately approved):** 5.2 evaluation preparation and 5.3 offline bounded proposals, then 5.4–5.6.

**Owner decisions outstanding:**
1. Authorize an independent review/pilot (named custodian, annotators, consent and retention terms, budget).
2. Approve or amend the proposed scorecard thresholds before any scoring.
3. Decide the B7t disposition (fix, replace with a reviewed contract, or accept) — no archival or xfail without explicit approval.
4. Decide whether dense-only CIKs should ever become executable (needs a separate identity-source design).
5. Confirm the default mode (`legacy` vs a safer default) and the session-limit operator note.
6. Whether to tag the checkpoint or push it (neither done).
7. Approve the 13 ignored evidence files' disposition (add `.gitignore` exceptions, or keep them local-only).

---

## 12. Quick commands

```powershell
python scripts/dev.py doctor
python scripts/dev.py test --portable
python scripts/verify_group3_b7v_handoff.py
python -m pytest tests -q -p no:cacheprovider          # full suite, ~14 min; expect 38 known B7t failures
python scripts/build_group5_5_1a_checkpoint.py manifest # read-only reconciliation of the checkpoint
```

Key documents: `project_plan/PROJECT_OVERVIEW.md`, `PHASE3_EXIT_AUDIT.md`, `GROUP3_B7U_ROOT_CAUSE_AND_ARCHITECTURE_DECISION.md`, `GROUP3_B7V_ENGINEERING_CLOSURE_REPORT.md`, `GROUP5_HYBRID_PRODUCT_CONTRACT.md`, `GROUP5_BASELINE_AND_RISK_REGISTER.md`, `GROUP5_5_1A_GIT_CHECKPOINT_REVIEW.md`.
