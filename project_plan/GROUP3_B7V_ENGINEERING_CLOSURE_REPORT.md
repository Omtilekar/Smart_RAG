# Group 3 B7v — Engineering closure report and release handoff

Date 2026-11-02. Author: Claude Code. **Same model lineage as the candidate and every earlier Group 3 probe: this is developer-side evidence, not independent validation. Signed off by: none.** B7v changed no production, UI, router, generator, validator, runtime or existing test code, and no frozen evidence.

## 1. Scope, verdicts and limits
| Verdict | Value |
|---|---|
| **Local engineering closure** | **CONDITIONAL GO** (see §7 for the disclosed conditions; no new hard-safety witness, no new failing test ID) |
| **Independent technical and human product evaluation** | **NOT ESTABLISHED** (no independent reviewer or custodian has signed or run anything; no human data exists) |
| **LAN / public / network release** | **NO GO** (not authorized; multi-worker, proxy, DNS-rebinding and exposure are unverified and release-blocking) |

What was completed locally is **Option A, an explicit, reviewed SEC filing-task workbench** (opt-in `workbench_v1`). It is **not** unrestricted question answering: a source-only question cannot be answered on the first turn, and a narrative result is a bounded summary over the selected literal topics, not an answer to the original question. The default route is still `legacy`, which executes prose by design. Not claimed: a green full suite, production readiness, general Q&A capability, network-security certification, real answer quality, or human task success.

## 2. Identity and state
- Branch `main`, HEAD `62e23fb7796fdb0da30fcf645055686732532e38`. **HEAD alone does not reproduce the candidate.** Working tree at preflight: 387 status lines = 69 tracked deletions + 18 tracked modifications (including `.env.example` and `Progress.md`, both modified before this work and left untouched) + 300 untracked; **0 staged**. The separate `RAG-router` worktree was not entered.
- **B7u5 frozen candidate:** 62 files, combined SHA-256 `28ad9cbd4f62cae9b8160d3e857f87ba1921fe78578eb303abdf5bd4670a8fc6` (recomputed from its manifest entries and **re-verified equal to the working tree today**: 0 differing files).
- **B7v bill of materials:** 616 files, combined SHA-256 `2af6175fcd94675958973bd61dd2f0257f471d9083ae594a0dc58451dce37f40` (`results/group3_b7v_candidate_bill_of_materials.json`; the B7v outputs themselves are hashed in §8, not in the BOM, to avoid self-reference). Git status of BOM files: 329 tracked-clean, 16 tracked-modified, 271 untracked, 0 ignored.
- **B7u1a checkpoint:** manifest SHA-256 `fc93bfa48c5c695f98066cff289ecca15bb1da013fa54e6c30ee56086d1d8da3`; snapshot files verified 198/198; live files unchanged since the checkpoint: 188, changed in later tasks (B7u3/B7u3a/B7u4/B7u4a): 10; missing: 0. The checkpoint originals were not touched.
- **Data identities:** catalogue checksum `584981f36f694803153bcfa06b2892fbb42412d1d87e75d276952763585979d6` (file `35650d11b866119525292555d3eb74001f513499390281274df22aed1ddbbb64`); dense inventory pairs hash `0f98ae04223105bd34e1559cd88381aa0b4fa728139235f43cf07f8de8282992`, complete, **table version 56**, 10,487,096 rows, 25,785 CIKs, 90,239 (CIK,FY) pairs, identity `158e6b0605ad483e882bef8611e7c3a3ecafc65100f246ab99e91578048d5501`; tag registry `configs/eval_tags.yaml` `fc307b5a9e2b52dda2f581664caf87deaea7e7ec85ecfd3f6f1b32eae8d836af`; alias registry `079b447771339a41ca45b1f6484092823329bb9f5e3f09e3a5e50fc5146f3173`; index config `88d03cbe45905c79c16a30ebce3d1fe359a8f8b20a334ad336c38f61a393fed0`. The 10.49 M-vector index is **not** part of any package and was not opened by B7v.
- **Effective defaults (from the code, not prose):** `create_app()` default `query_contract=legacy`; modes `legacy, confirmed_scope_v1, workbench_v1`; request boundary `enforce`; `local_server` host `127.0.0.1`, port 8000, default contract `legacy`, one worker, non-loopback refused. Boundary: 64 KiB body cap (65536 bytes), JSON depth 12, session issues 20/min, execute 30/min, prepare 120/min, ≤ 4 in flight, plan TTL 600 s. Accepted Option A contract versions: `confirmed_scope_v1` and the opt-in `workbench_v1` (confirmed engine + output policy v2 + read-only catalogue/coverage routes).

## 3. Work completed, separated by integration level (from commit messages, code and reports)
- **Offline experiments (never live):** B1/B3–B5 router research (query understanding, ML classifier bake-off, concept matcher, alias resolver) — committed as "offline router research" (`b79c744`); the alias resolver (`src/router/aliases.py`) is deliberately **not wired** into live code (static guards pin it). B7u2/B7u2a catalogue and dense-metadata scanner (`src/router/catalogue.py`, `src/eval/dense_metadata_coverage.py`) are offline; only their finished files are read by the workbench.
- **Live-capable code (default `legacy` and the opt-in confirmed contract):** B2/B6 metadata-scope routing, shared-name fix, comparison guard and concept matching integrated into `/query` (`b3aded3`); the B7a–B7t repair/validation cycles (reports `GROUP3_B7A…` through `GROUP3_B7S…`) hardened the confirmed contract; B7u3/B7u3a added the enforced loopback request boundary (session, plan, replay, size, Origin/Host rules).
- **Opt-in workbench:** B7u4 `workbench_v1` (catalogue search, three-state coverage, output policy v2, immutable run snapshot, New Chat reset) and B7u4a (inventory bound to identity + version + live row count; focus-theft fix; dense-only wording).
- **Never integrated / not started:** trained or constrained parsers (Options B/C, B7u6), unrestricted first-turn Q&A, any alias promotion, network deployment, human pilot, independent audit.
- The old B7s result (8 of 9 gates failed) is historical and is not erased by choosing Option A.

## 4. Fresh verification run by B7v (this task) — distinct from historical
| Check | Result (fresh) |
|---|---|
| `scripts/dev.py doctor` | all required checks PASS (Python; Virtual env; pip check; Core imports; config; storage) |
| Full portable suite, offline, no cache | **38 failed, 5,585 passed, 4 skipped**, 0 deselected |
| Failing node IDs vs B7u5's final | **identical** (`fresh_minus_b7u5 = []`), all in `tests/test_b7t_proposal_policy.py` |
| Skips | tests\test_b7u4_ui_state.py (opt-in); tests\test_b7u4a_inventory_binding.py (opt-in); tests\test_ollama_provider.py (environment); tests\test_openrouter_live_smoke.py (opt-in) |
| Focused security/workbench suites (B7u3, B7u3a, confirmed contract/API, B7u4, B7u4a, B7u5 integrity, API static safety) | 587 passed, 2 skipped, 1 warning in 15.40s |
| T1 authority/transport/output/catalogue matrix re-run (`--skip-real --skip-mutants`, output to scratch) | 117 requests, 0 failed, 0 unauthorized backend calls; 17 output cases and 8 catalogue checks pass |
| Real-app authority probes (real index handle + real `xbrl.duckdb`, fake provider) | 15/15 pass, 0 backend calls on unauthorized probes |
| Real-Chrome audit re-run, **redirected to a scratch trace file** | {'PASS': 32} in Chrome/156.0.8078.76; measured (requested, innerWidth) [[390, 390], [1280, 1280]]; page errors 0 |
| Integrity | candidate digest unchanged; frozen files unchanged; index tree hash identical (172 files); B7u5 outputs match their recorded hashes; tracked modifications 18 / deletions 69 identical to the preflight record |
**Historical, not re-measured by B7v:** the 13-case real-index binding matrix (R01) and the 10-mutant battery (10/10 after two harness repairs) last observed in B7u5; B7u5's own run counts (38 / 5,586 / 3). **Run-to-run difference, disclosed:** B7u5 recorded 5,586 passed / 3 skipped; this run recorded 5,585 passed / 4 skipped. The extra skip is `tests/test_ollama_provider.py:182` (the local Ollama server returned HTTP 500 for the model): an environment-dependent test, unrelated to the candidate and seen toggling in earlier tasks.

## 5. Exact known-failure baseline and B7t disposition
The 38 IDs (full list in `results/group3_b7v_regression_disposition.json`) are all in `tests/test_b7t_proposal_policy.py`: anchored_filing_idioms_are_not_relative ×2, comparison_intent_is_flagged_even_when_the_second_party_is_unknown ×2, explicit_fiscal_year_label_variants_are_suggested_without_flags ×6, guard_still_blocks_imperative_disregard_but_not_past_tense_description ×1, operative_override_phrasing_is_flagged_or_blocked ×9, ordinary_or_all_caps_words_never_suggest_one_word_registrants ×5, quoted_reported_or_legal_wording_is_not_flagged_as_override ×2, recommendation_requests_are_refused_as_advice ×6, relationships_and_temporal_comparisons_are_not_a_second_company ×3, relative_time_paraphrases_are_flagged ×2. **Status: UNRESOLVED HISTORICAL TESTS for the old proposal subsystem — not passing, not fixed, not skipped, not xfailed, not irrelevant.** They were not edited, deleted or relaxed. **The proposal logic is not dead code:** `ContractEngine.prepare()` runs it whenever an original-question note is supplied, in both `confirmed_scope_v1` and `workbench_v1`; source files referencing it: `src/api/app.py`, `src/api/comparison_guard.py`, `src/api/period_intent.py`, `src/api/query_contract.py`, `src/api/scope.py`. What fails is the quality of advisory flags/suggestions and note-stage advice/override wording; every one of these tests also asserts that prose never becomes a ready/digested plan and touches no backend, and those assertions are not what fails. Execution authority is unchanged.
**Proposal for the owner:** treat *local Option A closure* and *whole-repository all-green status* as different questions. Option A's explicitly selected workflow does not depend on these gates; the repository is **not** green. Any future proposal, prefill, or natural-language Q&A feature must carry these tests (or a prospectively reviewed replacement contract). Archival, retargeting, xfail or deletion needs explicit owner approval; none was done.

## 6. Limitations by mode
- **legacy (default):** executes prose by design through routing, retrieval and the provider; unreviewed exposure, local-only; no confirmation step; boundary enforced; no output policy v2.
- **confirmed_scope_v1:** typed task + plan required; first-turn source-only never answers; older output semantics (uncited or punctuation-only text can still be `answered`); advisory flags are the B7t-affected subsystem.
- **workbench_v1:** same executor and boundary; output policy v2; catalogue search of official names only; coverage is informational and fails closed to `unverified`; dense-only CIKs displayed as indexed metadata only and **not executable**; no alias, ticker, brand or parent resolution.
- **All modes:** fake-provider evidence only (no claim about factual support); retrieval relevance unverified; in-memory sessions/plans (a crash can leave an unknown outcome; exactly-once billing is not guaranteed); single process; `request_boundary="off"` is a trusted in-process test bypass (refused when real dependencies are built or via `local_server`); browser evidence is one scripted headless Chromium on Windows; the 31 legacy aliases are not independently adjudicated and the 27 quarantined seeds are not promoted; a `present` coverage state means indexed chunks, never a specific filing or an answer.
Full matrix and register: [GROUP3_B7V_CAPABILITY_AND_RISK_REGISTER.md](GROUP3_B7V_CAPABILITY_AND_RISK_REGISTER.md).

## 7. Recommendation
**Engineering complete locally — CONDITIONAL GO.** Conditions, all disclosed rather than hidden: (a) the candidate is uncommitted, so reproduction is at the manifest level (BOM + checkpoint + recipe), not by a Git ref; (b) the 38 B7t tests remain unresolved; (c) the legacy default and the 20/min session limit need an operator note; (d) results come from fake providers and developer-authored scripts. **Release approved: NOT ESTABLISHED.** Nothing here authorizes operator use beyond experiments, a real provider, quality claims, LAN/public deployment or parser research (B7u6 remains deferred).

## 8. Deliverables and SHA-256 (full)
| File | SHA-256 |
|---|---|
| `results/group3_b7v_candidate_bill_of_materials.json` | `5d23cf7fc52fe7cff9e00a1aa83a92cfd6f01ab5ef6bb55f3fa70991197c5aa3` |
| `results/group3_b7v_regression_disposition.json` | `5f60b4e3127998f9df86280e3299d31e5ab1474cdf94b450483645820dee7b72` |
| `results/group3_b7v_release_gate_matrix.json` | `6f8cb6fb03d93606ec1d40f833cdcaf07fb68d02448365b16b5b226a4a116a48` |
| `results/group3_b7v_preflight.jsonl` | `fd802c5ea82f688dfba3c29dd8d85ea5b7fcec5cd5e15ff8c3ecb5832514c413` |
| `project_plan/GROUP3_B7V_CAPABILITY_AND_RISK_REGISTER.md` | `3c59e1edb5b67b126088edfebfd78fa4d10e83531a932802f8fa53bdc494cfe6` |
| `project_plan/GROUP3_B7V_INDEPENDENT_REVIEW_AND_RELEASE_HANDOFF.md` | `301d377264ff92702513c29fbe563953f95b20088c4fb7c643267a0dd9104a1c` |
| `scripts/build_group3_b7v_closure.py` | `6146e27401987cca08066c2ddad1af248e73654b35056bb63fb4c40145b6cd00` |
| `scripts/verify_group3_b7v_handoff.py` | `921987653a09b18279b8db8f685cbe9e90fadae179e25fbc834061c592221ef1` |
| `tests/test_b7v_handoff.py` | `1f07611e6b7ee98efb7e433033fa44b4b26189ba2874daaceafb7a50ca6e3d51` |
This report's own hash is not listed (a file cannot contain its own digest); recompute it with `sha256sum`. **Reconstruct / verify** (no checkpoint original is touched): follow `reconstruction_recipe` in the BOM; `python scripts/verify_group3_b7v_handoff.py` checks the BOM digest, the B7u5 candidate digest, JSON/JSONL validity and the verdict logic; `python -m pytest tests/test_b7v_handoff.py -q -p no:cacheprovider`. Fresh-run logs are under `artifacts/group3_b7v_logs/` (git-ignored). `results/group3_b7v_preflight.jsonl` is the append-only preflight record. The commit **plan** (never executed) is in the BOM.

## 9. Paste-ready `Progress.md` entry (NOT appended — the owner has not authorized editing that file)
```text
## 2026-11-02 — Group 3 B7v: engineering closure + release handoff (CONDITIONAL GO local; NOT ESTABLISHED independent; NO GO network)
- Verification-only task: no production/test code changed. Candidate BOM (616 files, digest 2af6175f…) reconciles with the B7u5 62-file freeze (digest 28ad9cbd…) and the B7u1a checkpoint (198/198).
- Fresh: doctor PASS; suite 38 failed / 5,585 passed / 4 skipped, failing IDs identical to B7u5 (38, all tests/test_b7t_proposal_policy.py; unresolved, reachable from prepare); T1 117/117 with 0 unauthorized backend calls; real-app probes 15/15; Chrome 32/32 at measured 1280/390.
- Disclosed: candidate uncommitted (commit plan only); legacy default executes prose; fake-provider evidence only; independent audit and human study NOT ESTABLISHED.
```

## 10. Next actions (no approval is assumed)
- **Owner:** decide the six items in the handoff §5 (review/pilot authorization, dense-only executability, commit/tag, B7t disposition, default mode, session-limit note). STOP if any decision would require opening protected TEST (budget 0/3), a paid provider, or network exposure without its own authorization.
- **Independent engineer:** follow the handoff §2 from a fresh clone; re-run, do not countersign; stop and report on any listed STOP condition.
- **Evaluation custodian:** only after owner authorization: consent/retention terms, named independent annotators, schema review, then the 240-request pilot; never reuse developer probes as blind data.

## 11. Forbidden-action accounting
Protected TEST accesses **0/3**. No `git add/commit/tag/push/reset/clean/checkout/restore`; no branch change; `RAG-router` untouched. No edit to `src/**`, the static UI, existing tests, `.env.example`, `Progress.md`, or any B7s/B7t/B7u4/B7u4a/B7u5 file. No index, SQL or embedding access or write (the real-app probe reads index metadata and one real XBRL fact, read-only, exactly as in B7u4a/B7u5). No AWS, paid or live provider, external network call, install, download, participant contact or annotation spend. The browser re-run used an isolated throw-away Chrome profile on loopback and wrote to a scratch trace.
