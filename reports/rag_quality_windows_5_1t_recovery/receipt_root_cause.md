# Receipt root cause

Task 5.1s intentionally supported one attempt with a fixed output path and create-exclusive local_run_consumed.json. That record has no unique run identity, authorization identity or state lifecycle. The original 5.1t stop clause prevented extending it. The revised owner request explicitly authorized a separate new-run mechanism.

The existing CLI, receipt and reports remain unchanged. The new CLI uses reports/rag_quality_local_dev_receipts as its documented ledger store. This store has not been created for a real run because preflight failed. Synthetic tests use temporary directories only.

Each new receipt binds the exact frozen claims, scoring/index/Git identities, execution policy, operator acknowledgment and a task authorization ID to a generated UUIDv4. The recovery CLI hardcodes this task's single authorization ID; generating another UUID cannot reuse an already consumed authorization.
