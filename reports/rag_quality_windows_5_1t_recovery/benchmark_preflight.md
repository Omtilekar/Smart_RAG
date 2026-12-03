# Benchmark preflight

LOCAL DEV — AUTOMATED SILVER / CONTRACT EVALUATION

Start/end branch main, HEAD `11513fea1576cf7111321e7fb712776f67d2bdcd`; staging index empty. Complete original dirty-tree inventory and hashes are in preflight_state.json; all captured existing files remained byte-identical. Historical prompt deletions were preserved.

The new --preflight-only invocation requires explicit local mode and acknowledgment but cannot create a receipt. It verified HEAD, the old consumed receipt SHA-256, unchanged signed authorization implementation, frozen manifest/rule file pins, full 200-row source-evidence recomputation, scoring, candidate classification, exact eligible/quarantine scope and configured index identity. It then failed while opening the production index under the repaired boundary.

Current identities:

- parent_dataset_digest_sha256: `e5d83991d48abbb7a3d2f7e02c20bddb49f0a6382f4773ce39a9dd2d0503c376`
- parent_registry_digest_sha256: `791bcead4bd2d4c5dd2ee7b8b17e38da87a243e5dca2379a79d0f74020911efe`
- freeze_subset_digest_sha256: `e75521abeca41249fed99da9e17cb1e1290a20679e22b2edb29006af85fcfe6f`
- scoring_specification_sha256: `c48cc6b7902e79dcf5049a4b83e8ecc061249440bc360980751b9331ea25dcaf`
- production_index_identity_sha256: `158e6b0605ad483e882bef8611e7c3a3ecafc65100f246ab99e91578048d5501`
- eligible_question_ids_digest_sha256: `ac36d7e2034f4b5e790f7232519c1b06348db1b7a264d6c722ff4d8386766384`

Inventory: 200 candidate rows, 120 eligible (50 B/70 C), 80 quarantined. No promotion or source/scoring change. Protected TEST content remained closed.

Bounds unchanged: 120 questions, 50 retrieval backend calls, sequential execution, zero retries, 120 seconds/question, 7200-second loop, 50 MiB outputs, 28 GiB RSS, 7.5 GiB allocated GPU memory. Native timeouts stop issuing work; they cannot forcibly terminate an in-flight native call.

No new real receipt or run ID was created. The one fresh benchmark authorization was not consumed. No held-out retrieval, contract evaluation, model load, generation or judge call occurred.

Command: `.venv/Scripts/python.exe scripts/run_5_1t_local_dev.py --mode local-dev-scored --acknowledge-local-dev-silver-evaluation --preflight-only`. See preflight_log.txt. All later run gates remain uncompleted; no benchmark attempt followed.
