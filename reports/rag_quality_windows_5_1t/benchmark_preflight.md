# Benchmark preflight

Task 5.1t section 11 says: "If the existing implementation cannot distinguish a genuinely new authorized run from an unauthorized replay, stop and report the limitation." The local CLI has one fixed receipt/output path, no run-ID or task-authorization identity, and rejects every invocation after the receipt exists. No legitimate new-run procedure exists.

Branch/HEAD: `main` / `11513fea1576cf7111321e7fb712776f67d2bdcd`; staged entries: []. Complete tracked, deleted and untracked inventory plus potential edit-target hashes: preflight_state.json.

Consumed receipt: `reports/rag_quality_local_dev_5_1s/local_run_consumed.json`; SHA-256 `032b16e91a53a66b7fa962987a4ca5acd4be08bd4940457404b10c3f82662f00`. No new run identity or receipt created.

LanceDB: `C:\Om\Codes\RAG\artifacts\indexes_full\754d9c898772c332\ba99e2f7861c48bc\qwen3-embedding-0.6b_97b0c614`. DuckDB: `C:\Om\Codes\RAG\data\xbrl.duckdb`. Paths resolved from configuration; stores not opened. Index identity: `158e6b0605ad483e882bef8611e7c3a3ecafc65100f246ab99e91578048d5501`. Live count not checked.

Current candidate inventory: 200/120/80 source/eligible/quarantined, eligible B=50/C=70. Small previous artifact hashes match. Full source revalidation remains outstanding.

The CLI requires --mode local-dev-scored and --acknowledge-local-dev-silver-evaluation; there is no environment-enabled authorization or API/UI integration. Protected TEST loader path/classification/hash/row-membership gates remain unchanged; TEST content was not accessed.

Existing bounds remain unchanged: sequential 120 questions, 50 retrieval backend calls, zero retries, 120 seconds/question, 7200 seconds bounded loop. No benchmark started.
