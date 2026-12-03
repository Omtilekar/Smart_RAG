# Group 3 B7u1 — Preflight and current-state record

Inspected 2026-10-28 by the B7u1 preparation task. Source precedence applied: working-tree code and fresh test evidence over Astra's snapshot over progress prose. **Same agent lineage as the B7 work, not independent.** Nothing was committed, staged, reset, cleaned, restored, installed or downloaded; no paid or live-provider call was made; protected TEST was not opened.

## 1. Repository identity

| Item | Value |
|---|---|
| Worktree | `C:\Om\Codes\RAG`, branch `main` |
| HEAD | `62e23fb7796fdb0da30fcf645055686732532e38` (`Add Group 3 task prompts 4.B1-4.B6`). **HEAD does not contain the B7 candidate.** |
| Other worktree | `C:/Om/Codes/RAG-router` @ `a1f2a4b`, `experiment/group3-router-bakeoff`, reported *prunable*. Not entered. |
| Dirty state at start | 270 entries: 69 deleted + 14 modified tracked files, 187 untracked. At end: tracked counts unchanged (69 D, 14 M); untracked grew only by this task's new files (section 7). |
| Tracked modifications | `.env.example`, `Progress.md` (both pre-existing: +12 and +120 lines vs HEAD), `src/api/{app,comparison_guard,schemas,scope,service}.py`, `src/api/static/{app.js,index.html,styles.css}`, `src/generation/minimal.py`, `src/guards/input.py`, `src/router/understanding.py`, `tests/test_api_metadata_routing.py`. |
| Tracked deletions | Mostly historical `prompts/**` files and `project_plan/task_4.A_production_dense_retriever_integration.md` removed from the working tree (still in HEAD). Unrelated to B7u; left alone. |
| Untracked, candidate-relevant | `src/api/{query_contract,period_intent,identity_boundary}.py`, `tests/test_confirmed_query_{api,contract}.py`, `tests/test_confirmed_shared_components.py`, B7a–B7t configs, scripts, results, prompts and plans. |
| Untracked, unrelated | `.archify/`, `CLEANUP_ANALYSIS.md`, `project_plan/architecture*.{d2,png,svg}`, a screenshot PNG. |
| `AGENTS.md` | None found by the B7u research; not re-searched exhaustively here. |

## 2. Source documents

All three Astra documents are inside the repository (untracked), so no external copy was needed:

| Document | SHA-256 (first 16) |
|---|---|
| `project_plan/GROUP3_B7U_ROOT_CAUSE_AND_ARCHITECTURE_DECISION.md` | CB6F8DC549D7E4CE |
| `project_plan/GROUP3_B7U_EVALUATION_PROTOCOL.md` | 82D53467CB2048DD |
| `project_plan/GROUP3_B7U_EXTERNAL_RESEARCH.md` | 2F3A90B4DAB6C450 |

Read in full. Also read: the six milestone prompts, `app.py` 98–215, `query_contract.py` 26–62 and 268–367, `minimal.py` 150–190, `app.js` 458–502 and 590–615. I did **not** re-read every B1–B7r design artifact, the B7s report/ledger in full, `Progress.md`, `dependencies.py`, `scope.py`, `period_intent.py`, `understanding.py`, `concepts.py`, `aliases.py`, `cache.py`, `production.py`, `xbrl_lookup.py` or `guards/*.py`; for those, statements below rely on Astra's report and are marked as such.

## 3. Candidate fingerprints (full SHA-256)

The first five equal the fingerprints published in the ADR section 10 — independent confirmation that the working tree is the candidate Astra described.

```text
b3eb073713b1654f099058e09d8f83b5533b80e049e6cac3518f1b6de53aa130  src/api/app.py
032c98ee3052673a7ebeb42959f50dafe096d7cf5a8749b8e039fb18f905caef  src/api/query_contract.py
9821d1dd3662a1effec9d2b4edd153419d4941bff1fe7ebc57fffd3dbd9d1caa  src/api/static/app.js
95ed29a7b52e6777b76e2f2fd24befa53f9467c8a3280a2bbc46ccece129919f  src/generation/minimal.py
2fd106b97b47233bc18d7a9afbf3b5eb2dc11f783c22036bd7af2f2ae4b90b42  src/guards/input.py
8fa37b8130c62499627dabb29faaff68af3b944699ec11b8b1ca25afa7d37164  src/api/service.py
84aef8af41948bf74a7a3f68b6221a33e219e53e576bcf71d0f80df194404a6d  src/api/dependencies.py
b9dd43d83b90a12a95c331439745ee1ac84d92ec8bbd743e7f99d0bb1479c9a3  src/api/scope.py
33c4fe9b45f87a50da6b06c47e0db71d5209b861a20d28a35f9bc32fbda1a0d0  src/api/period_intent.py
efc8179ccc1a0703e74911ebcd8479b60fab2f6d891c151d9529c6fff3f8d952  src/router/understanding.py
1d50cd31adbb747b379e3e930501675b18efec8d9e5ea42723972f4983f6ebad  src/router/concepts.py
add1349eeda739ed9a9ba0b397d594c206496f93c01a1e14edb4f16884f417ac  src/router/aliases.py
32978992771861748a7038a0c502ecb5f33947b88b967c7fc0363e6625d57503  src/retrieval/cache.py
78342f560544862a2ccf4b04eea2f955ee43ebb43f0eea636a60c88b7045b850  src/retrieval/production.py
f49d552391381657b86b12667b3f947b7678d6b81ab01291586baa47ef857641  src/sql/xbrl_lookup.py
f181de0d92801b0440f84ca2adc9a0c3f48531a8468753ae46ad106278558086  src/guards/output.py
b49e8a92a74d90583c20e0959f76484b24d0d4fa208c67138d13ffdb29b10c72  src/api/static/index.html
```

Frozen/preserved (hashed before and unchanged after): `.env.example` `07d15752…e1162`, `Progress.md` `399942c5…c37`, `configs/phase_4_4_full_corpus_vector_index.json` `88d03cbe…fed0`, `configs/group3_b7t_remediation_validation.json` `941fdd0d…c15b`, `results/group3_b7s_independent_post_repair_validation.json` `793dee52…cfb`, `results/group3_b7s_oracle_mutant_and_corrections_ledger.json` `288d1cce…157b`, `results/group3_b7t_baseline_pre_patch.json` `93dfd6c6…f2d5`.

**B7t is unimplemented:** all eight paths in the B7t manifest's `candidate_before_sha256` (`query_contract.py`, `app.py`, `schemas.py`, `service.py`, `guards/input.py`, `generation/minimal.py`, `static/app.js`, `config.py`) still match their pre-patch hashes.

## 4. Mode reachability (code, not a deployed service)

No running service was queried; this is what the source allows.

- **Default is legacy.** `create_app(..., query_contract="legacy")` (`app.py:56`); the module's documented command is `uvicorn src.api.app:create_app --factory --host 0.0.0.0 --port 8000` (`app.py:15`), which yields legacy mode listening on all interfaces. Legacy exposes `/health`, `/status`, `/query` only (pinned by `test_default_app_is_the_unchanged_legacy_contract`).
- **Confirmed is opt-in**, via the factory argument only (`query_contract="confirmed_scope_v1"`). It adds `/query/prepare` and `/query/execute` (`app.py:164-197`) and `/status` reports `query_contract`. In confirmed mode `/query` rejects prose (`:123-131`).
- **Trace (confirmed):** original text → `app.js:491` → `POST /query/prepare` → `ContractEngine.prepare` (advisory suggestions; loaded registry only, no facts/retrieval/cache/provider) → user edits fields → `POST /query/execute` → `ContractEngine.authorize` (re-validate + digest compare) → `execute_authorized` → exactly one of structured XBRL (no dense fallback) or scoped dense (`CachedRetriever` → `ProductionDenseRetriever`) → per-row scope recheck → retrieval-security/context guards → provider → output validation → response with accepted task and scope statement → UI renders as text.
- **Trace (legacy):** `/query` → `handle_query` → input guard → `ScopePolicy.precheck` → understanding → structured router / R2 concept matcher → scoped dense → generator. Uses the original question; behaviour differs from confirmed mode.
- Per Astra, the gazetteer builder preserves all `(name,CIK)` pairs (older overwrite defect repaired) and R2 concept matching is live-capable; `src/router/aliases.py` is not imported by live code. I did not re-verify these three by source inspection.

## 5. Verification run in this task

All offline (`HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `PYTHONDONTWRITEBYTECODE=1`, `-p no:cacheprovider`), fake backends.

| Check | Result |
|---|---|
| `python scripts/dev.py doctor` | Required foundation: Python 3.11.9, venv, `pip check`, core imports, config, storage all PASS. Optional: local data AVAILABLE, CUDA AVAILABLE. |
| Astra's focused run (`test_b7t_proposal_policy`, `test_confirmed_query_contract`, `test_confirmed_query_api`, `test_b7n_output_integrity`) | **38 failed, 313 passed** (351), 1 warning — identical to Astra's snapshot. |
| Portable suite, expression `not local_data and not gpu and not model and not generation_api and not ollama` (the expression `scripts/dev.py` uses; I invoked pytest directly to suppress cache writes) | Before adding tests: **38 failed, 5,062 passed, 39 deselected**. After adding this task's 58: **38 failed, 5,120 passed, 39 deselected**. All 38 failures are in `tests/test_b7t_proposal_policy.py`; none elsewhere. The suite is **not** green. |
| New tests alone (`tests/test_b7u1_natural_schema.py`) | 58 passed. |
| Constructed-request probes (fake backends, `results/group3_b7u1_reproduction_probes.json`, 15 probes) | See section 6. |

Not run: real-index smoke, real provider, browser interaction, physical row recount, model-asset checks, concurrent GPU memory, protected TEST.

## 6. Reproduced probes (fake retriever/provider; CIK 111, FY2019, narrative)

| Probe | Result |
|---|---|
| `text/plain` + `Origin: https://untrusted.invalid`, valid digest | HTTP 200 `answered`, dense +1, provider +1 |
| `text/plain` + `Origin: null`, same digest | 200 `answered`, provider +1 (cache hit) |
| `application/x-www-form-urlencoded`, no Origin, same digest | 200 `answered`, provider +1 |
| JSON replay of the same digest | 200 `answered`, provider +1 |
| Digest minted by a *different* app instance | 200 `answered`, dense +1, provider +1 |
| Execute with no `prepare` on this instance | 200 `answered`, dense +1, provider +1 |
| 2 MB malformed body | 200 `rejected` `scope_task_invalid`, zero backend calls (read fully; no byte bound shown) |
| Duplicate-key body | `rejected` `scope_task_invalid` — **inconclusive** about last-key-wins (rejected for another reason) |
| Provider output `[[ ]]`, U+1F600, `...!?`, bare `42`, uncited prose | each `answered`, 0 citations |
| Provider output empty, zero-width-only | `rejected` `generation_failed` |

What this establishes: the server accepts those constructed requests and spends provider calls on replay. What it does **not**: browser delivery, CORS/response readability, cookies, or any hostile-page exploit — TestClient models none of these. The legacy route was not probed.

## 7. Frozen-artifact and scope confirmation

- Index config: Qwen/Qwen3-Embedding-0.6B, revision `97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3`, 1024-d float32, index identity `158e6b0605ad483e882bef8611e7c3a3ecafc65100f246ab99e91578048d5501` — matches the ADR. The 10,487,096-row figure appears in existing result files; it is a manifest claim and was **not** recounted. File hash of the config unchanged.
- Dense FY 1993–2020 and structured XBRL FY 2016–2020 are the constants at `query_contract.py:36-37`; no unscoped fallback or index rebuild was touched.
- Protected TEST budget is 0/3 per the ADR; this task opened no protected file and cannot independently verify the counter.

**Files created by this task (all new; nothing existing was modified):** `src/eval/natural_schema.py`, `tests/test_b7u1_natural_schema.py`, `results/group3_b7u1_reproduction_probes.json`, and in `project_plan/`: `GROUP3_B7U1_PRODUCT_CONTRACT.md`, `GROUP3_B7U1_PILOT_PREPARATION.md`, `GROUP3_B7U1_MILESTONE_PROMPT_GAP_ASSESSMENT.md`, this file. `Progress.md` was **not** appended: it is a preserved, already-modified file and the master prompt allows an entry only "if permitted"; none was granted.
