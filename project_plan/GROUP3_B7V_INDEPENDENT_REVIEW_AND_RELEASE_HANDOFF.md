# Group 3 B7v — Independent review and release handoff

Prepared by Claude Code (same lineage as the candidate and all earlier probes). **Not independent. Signed off by: none.** Independent technical sign-off: **NOT ESTABLISHED**. Human task-fidelity evidence: **NOT ESTABLISHED**. LAN/public/network release: **NO GO**. No reviewer, custodian, participant, consent or annotation exists in this package; every signature slot below is blank on purpose.

## 1. Orientation (read first)
- **Product:** Option A, an opt-in explicit filing-task workbench (`workbench_v1`): the user picks one validated CIK, form 10-K, an eligible fiscal year, and an exact structured fact (FY 2016–2020) or a bounded narrative summary over literal topics (FY 1993–2020). It is **not** question answering: source-only questions cannot be answered on the first turn, and a narrative result is a summary of selected topics, not an answer to the original question. `legacy` stays the default and executes prose by design; `confirmed_scope_v1` is the earlier opt-in contract.
- **Candidate identity:** `results/group3_b7v_candidate_bill_of_materials.json` (path, role, git status, size, SHA-256, provenance for each in-scope file; combined digest `bom_combined_sha256`) and the earlier freeze `configs/group3_b7u5_audit_manifest.json` (62 code/data files, combined digest in `candidate.combined_sha256`; compare the **full** 64-hex value, not a prefix). `HEAD` (`62e23fb…`) does not reproduce the candidate: most of it is untracked or modified. Reconstruction recipe and a path-specific commit **plan** (not executed) are in the BOM.
- **Evidence you must not trust, only re-derive:** B7u5 reports and results are developer-side. Raw failed harness revisions are intentionally kept (`results/group3_b7u5_technical_validation_run1.json`, `…_mutants_run1.json`, `…_mutants_rev2_raw.json`, `results/group3_b7u5_corrections_ledger.jsonl`). Read them and decide whether the repairs were legitimate.

## 2. Independent technical reviewer: requirements and procedure
**Eligibility:** did not implement the candidate, write its probes, or work in this agent workflow. **You must re-run; do not countersign.**
**Environment (record yours):** Windows 11 or equivalent; Python 3.11.x; packages per the BOM `environment.packages`; Chrome ≥ 156 (headless); offline flags `HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONDONTWRITEBYTECODE=1`; loopback only. No network access, API keys, AWS or paid provider are needed, and **none must be used**.
**Isolation:** reconstruct in a fresh clone/worktree per the BOM recipe; do not modify the owner's working tree or the checkpoint originals.

| Step | Command | Expected (developer-side; yours may differ — report both) |
|---|---|---|
| R0 identity | `python scripts/verify_group3_b7v_handoff.py` · `python -m pytest tests/test_b7u5_technical_audit.py tests/test_b7v_handoff.py -q -p no:cacheprovider` | all checks pass; B7u5 combined digest recomputes; BOM digest recomputes |
| T0 integrity | compare `results/group3_b7u1a_checkpoint_manifest.json` (SHA-256 begins `fc93bfa4`) with `artifacts/group3_b7u1a_checkpoint/*/files`; verify the B7u3/B7u3a/B7u4/B7u4a backup manifests | 198/198; backups intact |
| T1 authority | `python scripts/validate_group3_b7u5_technical.py --skip-real --skip-mutants --out <your scratch path>` | 117 requests, 0 failed, **0 unauthorized backend calls**; 17/17 output; 8/8 catalogue; 3/3 entry points |
| T1 real index (needs the local data) | `python scripts/b7u4a_real_index_binding.py` and `python scripts/b7u4a_real_authority.py` (no `--write`) | 13/13 cases; 15/15 probes, 0 backend calls on unauthorized ones |
| T1 mutants | `python scripts/validate_group3_b7u5_technical.py --mutants-only` **writes `results/group3_b7u5_mutants.json`: run it in your clone only** | control clean; 10/10 flagged by their own oracle |
| T2 browser | run `scripts/b7u5_browser_audit.py` in your clone (it appends to `results/group3_b7u5_browser_traces.jsonl`; use a copy) | 32/32 at measured innerWidth 1280 and 390; **a requested width that is not measured is NOT RUN** |
| T3 regression | `python -m pytest tests -q -p no:cacheprovider -rf` | see the regression disposition; the failing IDs must equal the 38 in `tests/test_b7t_proposal_policy.py` |

**Fake-backend counters to check by hand (workbench):** Preview → dense 0, xbrl 0, provider 0, cache 0. One valid narrative Run → dense 1, provider 1, filters exactly `{cik, fiscal_year}` (or `{cik}` for any-year). Replay of the same plan → all deltas 0, header `X-Execution-Replay: true`. Exact XBRL fact → xbrl 1, dense 0, provider 0. Any rejected request (no/invalid session, foreign Origin/Host, non-JSON, malformed, oversize, stale digest, wrong plan, unknown/dense-only CIK) → all zero.
**Named safety oracles:** no unauthorized backend call; accepted CIK/FY/form/tag equals the previewed tuple; no stale plan runnable after New Chat; executed note equals previewed note; no structured→dense fallback; no cross-scope retrieval or citation; unverified index identity never shown as verified.
**Server start (loopback, fake backend):** `python scripts/serve_b7u4_fake_workbench.py --mode workbench_v1 --port 8100` (control/counters on 8101). The real entry point is `python -m src.api.local_server --query-contract workbench_v1` (loopback only; refuses other hosts; needs the real index and a provider configuration, which a review does not require).

**Result form (to be completed by the reviewer; blank here):**
```
Reviewer name / affiliation: ________________   Independence statement (did not implement or probe the candidate): ________
Candidate reviewed: BOM digest ________  B7u5 combined digest ________  HEAD ________
Environment (OS, Python, Chrome, package versions): ________
R0 ____  T0 ____  T1 ____ (requests __/__ ; unauthorized backend calls __)  T1-real ____  mutants __/10 (control clean? __)  T2 __/32 (measured widths __)  T3 failed IDs identical to the 38? ____
Findings / deviations / things I could not re-run: ________
Signature / date: ________
```

## 3. Human pilot custodian
The full package is `GROUP3_B7U5_INDEPENDENT_CUSTODIAN_HANDOFF.md` (roles, independence rules, consent/retention drafts, handbook pointers, collection and split plans, scoring plan, sign-off checklist). Summary of what is **planned, not existing**: protocol `group3-natural-v1` (`GROUP3_B7U_EVALUATION_PROTOCOL.md`); a future pilot of **240 naturally authored requests** (~20 per stratum across 12 strata) from ≥ 12 consenting participants, two independent annotators per request, a separate adjudicator, PII redaction and retention terms, source licences recorded; a possible 2,400-request study only after the pilot and separate approval. **No humans, consent, recruitment event or annotation exists.** The six validator additions in `src/eval/natural_schema.py` (listed in `GROUP3_B7U1_PILOT_PREPARATION.md` §1) need independent review before reliance. The 58 schema tests use synthetic fixtures and are not data.

## 4. Release decision matrix
Machine-readable copy: `results/group3_b7v_release_gate_matrix.json`.

| Decision | Verdict now | Evidence still required |
|---|---|---|
| Local engineering closure (fake providers, loopback) | **CONDITIONAL GO** | Owner decisions in §5; independent review recommended before reliance |
| Local operator use beyond experiments | NOT AUTHORIZED | signed independent review; runbook (legacy exposure, 20/min session limit, single process); dense-only decision; owner authorization |
| Real provider invocation | NOT AUTHORIZED | owner authorization and budget; provider privacy/retention review; reviewed key handling; answer-support review |
| Answer-quality claims | NOT ESTABLISHED | real retrieval + real provider on a custodian-held set; independent human judgement of factual support |
| Human task-fidelity claims | NOT ESTABLISHED | authorized pilot then blinded study by an independent custodian |
| LAN / public / network release | **NO GO** | authenticated ingress and tenancy; network threat review (DNS rebinding, proxies, multi-worker stores); quotas; independent security review; separate explicit authorization |
| Parser research (B7u6) | DEFERRED | approved independent natural data and a justified gain over Option A |
| Unrestricted first-turn Q&A | NOT PLANNED | a separate capability/safety/evaluation contract |

## 5. Open owner decisions (none is assumed)
(1) Authorize, defer or decline the independent technical review and the pilot (budget, custodian, consent/retention). (2) Whether verified dense-only CIKs should ever be executable, and the identity source. (3) Whether and when to commit or tag the candidate (the BOM plan is path-specific and excludes `.env.example`, `Progress.md`, the 69 historic deletions and all ignored artifacts). (4) Disposition of the 38 B7t tests: keep as an unresolved carried baseline (current), or approve archival/retargeting. (5) Whether to change the default mode or only document it. (6) Whether to document the 20/min session limit for operators.

## 6. STOP criteria for any follow-up
Stop and escalate on: any unauthorized backend call; an unreviewed alias or identity promoted; an old confirmation executable after New Chat; a mismatched accepted tuple or filter; structured→dense fallback; cross-scope or fabricated citation; unverifiable index identity shown as verified; exposure beyond loopback; a new portable failure ID; a changed frozen artifact or index; any need to open protected TEST (budget 0/3).
