# Pilot execution plan (future; nothing here is executed by 5.1n)

Identity block recorded in every run: dataset version/hash; gold-evidence version/hash; rubric version; retriever config + index identity hash (`158e6b06…`); embedding identity; generator model ID/digest; judge model ID/digest; prompt template hash; evaluation-script git SHA (repo checkpoint `11513fea…` or its successor); result-package hash; cache modes; run budget. Silent model/version changes, manual overrides without a log entry, and prompt edits after seeing failures invalidate the run.

| # | Stage | Depends on | Needs owner authorization? | Stop condition |
|---|---|---|---|---|
| 0 | Approve this design, thresholds, matching rules, budget, privacy policy | this report | **Yes** | any item unresolved |
| 1 | Approve dataset schema and rubric v1 | 0 | **Yes** (rubric/thresholds frozen) | schema validation fails on a sample |
| 2 | Source gold evidence independently (XBRL + filing spans) | 1; named annotators/custodian | **Yes** (people, time) | < 200 verified items → shrink pilot, do not pad |
| 3 | Human-review the reference set; adjudicate | 2 | Yes (reviewers) | disputed items > agreed cap → drop them |
| 4 | Freeze dataset/evidence/rubric hashes; non-overlap audit vs DEV/CI/TEST **manifests only** | 3 | no | overlap found → replace items |
| 5 | Retrieval-only pilot (scoped and diagnostic unfiltered arms) | 4 | no (local, read-only index) | any TEST access, any index write |
| 6 | Retrieval-miss analysis; freeze evidence packages | 5 | no | do **not** tune retrieval on pilot items and re-score the same items; a fix creates a new DEV iteration |
| 7 | Cloud generation baseline | 6; privacy/budget approved | **Yes** (spend, model, data sharing) | budget/rate/anomaly kill switch |
| 8 | Local generation comparison (gpt-oss:20b, qwen3.5:9b) | 6 | no | VRAM/CPU time unacceptable → smaller model, log it |
| 9 | Independent judging (cross-family) + deterministic scoring | 7/8 | Yes if cloud judge | judge–human κ below approved floor → human-only headline |
| 10 | Human adjudication of the audit sample and all S0/S1 cases | 9 | Yes (reviewers) | S0 witnesses → blocker report |
| 11 | Error taxonomy + scorecard | 10 | no | |
| 12 | Decide on another DEV iteration (new frozen v2) | 11 | **Yes** | thresholds may not be changed post hoc |

Pre-implementation tasks to schedule: (a) retrieval-only runner with identity logging; (b) evidence-package freezer; (c) claim-label tooling and rubric v1; (d) payload builder with fake provider + redaction checker; (e) cost estimator; (f) review packet generator (blind). Each is a code task needing its own allow-list and tests (none written here).

Protected TEST, deployment, and release remain separate gates. Independent authentication of the 5.1k checkpoint is still pending, so any results are "checkpoint-content verified, not independently authenticated."
