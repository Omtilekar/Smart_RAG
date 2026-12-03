# Historical attestation and reproducibility

The live CLI's historical B7u5 and B7v sections passed. Independently compared exact current SHA-256 values for `configs/group3_b7u5_audit_manifest.json`, `results/group3_b7v_candidate_bill_of_materials.json`, `results/group3_b7v_release_gate_matrix.json`, and `results/group5_5_1a_reviewed_checkpoint_manifest.json` with the candidate manifest: all four matched. `git diff --exit-code` for these four paths was clean; `git status --short` listed none. The 5.1g verifier reads the fixed 5.1a commit `8cce38c45f5b70fa015a4a99106b5807a7408470` for historical B7u5 and B7v reconstruction. The B7u5 freeze has 62 files and is not replaced by the 5.1g candidate.

The B7u5 test formerly compared the *current* working tree against a historical freeze. It now asserts `historical_b7u5()==[]`. The B7v tests now run the old `verify_group3_b7v_handoff` assertions against a materialized historical root. In the live tree, with local-only evidence present, those checks pass. In a clean checkout, three B7v tests skip when only enumerated unversioned-evidence or exact-byte errors are returned. The CLI in that isolated worktree explicitly fails historical B7v and lists the unavailable paths; it does not silently report a pass. A skip still means historical B7v attestation was **not completed there**.

These are distinct claims:

| Claim | Finding |
|---|---|
| Historical checkpoint validity | The four frozen evidence files are unchanged by exact hash and Git diff; B7u5/B7v historical CLI checks pass with live local evidence. |
| Current 5.1g validity | Seven current file hashes match the supplied manifest, but mutable-manifest tamper probes invalidate identity assurance. |
| Git reproducibility | The 5.1a commit plus the 5.1f three-file patch does not reconstruct four 5.1g verification paths. A fresh worktree required copying all seven candidate files plus manifest/patch from the live workspace. No new commit exists. |
| Runtime reproducibility | The dense index (recorded identity `158e6b0605ad483e882bef8611e7c3a3ecafc65100f246ab99e91578048d5501`, 10,487,096 rows) and `data/xbrl.duckdb` are outside Git and were not rehashed or rebuilt. Portable tests use fakes/offline fixtures. |

For full B7v attestation, Git-excluded evidence includes `results/group3_b7i_doctor.log`, `group3_b7i_non_generation.log`, `group3_b7i_portable_initial.log`, `group3_b7i_root_targeted.log`, `group3_b7u3_request_boundary_cases.jsonl`, `group3_b7u3a_browser_cases.jsonl`, `group3_b7u4_browser_traces.jsonl`, `group3_b7u4_corrections_ledger.jsonl`, `group3_b7u4a_confirmed_mode_browser.jsonl`, `group3_b7u4a_corrections_ledger.jsonl`, `group3_b7u5_browser_traces.jsonl`, `group3_b7u5_corrections_ledger.jsonl`, and `group3_b7v_preflight.jsonl`. Four tracked files also need exact mixed-EOL worktree bytes unavailable from normalized Git blobs: `results/group3_b7r_corrections_ledger.json`, `results/group3_b7s_oracle_mutant_and_corrections_ledger.json`, `tests/test_prompt_cache.py`, and `tests/test_query_understanding.py`. The 5.1a verification receipt `results/group5_5_1a_checkpoint_verification.json` is local-only. These dependencies must be preserved or separately packaged and hash-verified for a fully reproducible review.

The historical B7v signed reviewer slots remain empty. Its independent technical/human evaluation is not established and network release remains NO GO.
