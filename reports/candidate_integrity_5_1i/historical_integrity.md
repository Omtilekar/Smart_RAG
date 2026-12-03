# Historical checkpoint integrity

Starting and ending branch/HEAD are `main` and `8cce38c45f5b70fa015a4a99106b5807a7408470`. Exact SHA-256 values of the B7u5 manifest, B7v BOM, B7v release-gate matrix, and 5.1a reviewed checkpoint manifest match preflight and the 5.1g record. The Git index hash is unchanged; no files are staged. Of 119 pre-existing unrelated dirty files hashed during this task, none changed. See [preflight](preflight.json) and [Git safety evidence](git_safety_observed.json).

The historical sections of `scripts/verify_group5_5_1g_candidate.py` report B7u5 PASS and B7v PASS on the live tree. Its current 5.1g section now deliberately fails, reporting unanchored legacy identity and drift in files superseded by 5.1i. This is expected and does not overwrite or re-identify the 5.1g historical manifest.

Full B7v attestation requires the 13 local-only logs/JSONL files and four exact mixed-line-ending worktree files recorded in [5.1h historical review](../independent_review_5_1h/historical_attestation_review.md). Those files are not included in the source reconstruction patch. Dense-index identity and row count are references from the earlier BOM; the index and `data/xbrl.duckdb` were not rehashed. Source reconstruction therefore does not establish full runtime reproduction.
