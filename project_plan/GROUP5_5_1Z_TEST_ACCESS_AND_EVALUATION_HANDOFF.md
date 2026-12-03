# Protected TEST audit and independent evaluation handoff

Date: 2026-12-01. The 5.1y report records four direct reads of the protected TEST JSON during routine tests, and reports earlier 5.1x runs of the same test. The test also read the unsplit Phase 2.3 parent, which contains TEST questions. A separate routine local-data test read that parent as well; its historical execution count is not established. These reads bypassed the sanctioned access logger. The 5.1y report states that the content was neither printed nor used; this audit did not independently verify process histories or content exposure. Preserve the original 5.1y report as the primary evidence.

The access ledger was queried read-only for kind, timestamp, purpose and run number only, without opening TEST content. It contained two build_validation records on 2026-09-01 and zero evaluation_access records. The documented three-run budget counts evaluation_access records, so the recorded official consumption is 0/3; the unlogged reads cannot be inferred from that ledger and remain a policy breach. This is not a finding that the TEST set remains uncontaminated or an authorization for its use.

## Fix and scope

`tests/test_dev_test_split.py::test_real_split_artifacts` now validates DEV and CI hashes and cross-split IDs using the tracked manifest and summary; it no longer opens TEST or the unsplit parent. It no longer verifies the TEST payload hash or cross-split company content, which would require controlled TEST access. `tests/test_evaluation_dataset.py::test_real_dataset_schema_and_provenance` now validates the DEV split rather than the unsplit parent. `tests/test_protected_local_data_safety.py` runs both checks in a child with an audit hook denying opens of the two protected files. Python audit hooks do not constrain native code or child processes; the regression is scoped to these Python tests.

## Reviewer probes

All 28 previously external 5.1x reviewer files were recovered and byte-verified against the recorded 5.1y SHA-256 inventory. Copies and a manifest are in `eval_datasets/dev_exposure_probes_5_1x/`. They are exposed development material by the same model lineage, not independent or held-out questions. The 10 previous in-repo copies and empty file remain as before. The unchanged validator inventory continues to resolve these copies by hash when called with:

```powershell
.\.venv\Scripts\python.exe scripts/validate_independent_eval_5_1y.py --exposure-copies-dir eval_datasets/dev_exposure_probes_5_1x
```

The empty-template validation reports PENDING, 0 errors and 0 warnings. This removes the 28 missing-exposure warnings; it does not create independently authored data or prove no other contamination.

## Independent evaluation: handoff

Use `eval_datasets/independent_eval_5_1y/PROTOCOL.md`, its field dictionary and seven blank CSV templates. Recruit human authors who did not implement or tune the system, separate annotators and judges, and a custodian; keep their role roster and blind questions outside the repository. Authors should formulate questions independently of answer text. Annotators must verify filings, periods, source spans and expected behavior; reconcile disagreements before freezing. Run the validator with the preserved exposure copies and the protocol's custodian context before any scoring. Thresholds remain proposals; the owner and independent reviewers must approve them before an evaluation can be considered ready.

The production-session harness, authorized filing/XBRL and citation extraction, chunk mapper and retrieval analysis remain unbuilt. No human authors, annotators or judges have been recruited by this task. No evaluation or readiness claim can be made until those dependencies are fulfilled.

## Legacy exact-fact investigation

Replayed the 15 A-row failures reported in `reports/rag_quality_contract_5_1y/shipped_r1.json` through `ContractRuntime.run` and the real legacy `handle_query`, with backend spies and the production gazetteer/registry loaded from read-only XBRL DuckDB. All 15 again returned `scope_multi_value_unsupported`, with `unrecognized_coordinated_entity`. Tracing `comparison_reasons` identifies nine rows triggering the capitalized entity-like check (line 212), and six rows triggering checks around parenthesized `benefit` or `asc` (lines 192/224). These are development-exposed, synthetic/spy-path observations; a matched workbench result and independent adjudication were not added.

No legacy guard, identity, date or retrieval default was changed. Those checks also protect against unknown additional entities; a general vocabulary or punctuation exemption is not established safe by this replay. Build a candidate on a separate branch of evidence and test unknown entity, parenthesized entity and ordinary financial terminology counterexamples before considering any relaxation.

## Validation

- Split/evaluation test files: 82 passed, including the two real-data checks.
- Protected-content regression subprocess: 1 passed, denying both protected paths while executing those checks.
- Local-data selection under an independent process audit hook denying both protected paths: 27 passed, 6,590 deselected, one existing Starlette deprecation warning. The run started before the new regression test was added; that regression was run separately.
- Independent-evaluation validator with preserved copies: PENDING, zero errors, zero warnings, zero independent questions.
