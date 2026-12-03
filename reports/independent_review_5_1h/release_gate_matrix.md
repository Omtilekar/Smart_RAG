# Task 5.1h release gate matrix

| Gate | Decision | Evidence and remaining requirement |
|---|---|---|
| Engineering Git checkpoint | **NO-GO** | Regression counts and live historical checks pass, but mutable-manifest/path/ancestry tamper cases are accepted. The seven-file candidate is not reconstructible from Git plus the three-file patch. Repair integrity checks and supply a complete reproducible candidate package, then request a separate controlled checkpoint task. Do not stage the current candidate. |
| Independent technical sign-off | **PENDING** | This is self-review by the 5.1f/5.1g workflow. An eligible reviewer must independently inspect and rerun the corrected package outside this agent workflow. The observed advisory uppercase-name false negative needs disposition. |
| Independent human product sign-off | **PENDING** | B7v signature slots are blank. No independent human factual/task-fidelity assessment was obtained. |
| Factual quality evaluation | **NOT ESTABLISHED** | Portable fake-provider tests prove contracts, not real retrieval/answer quality. A separately authorized, custodian-held evaluation is needed before quality claims. |
| Protected TEST | **NOT READY** | No checkpoint or independent acceptance; protected TEST was not opened. Use only under its separate authorization and budget after prior gates. |
| Local operator use beyond experiments | **NOT AUTHORIZED** | B7v handoff requires signed independent review, operational runbook/owner decisions, and explicit authorization. Current local fake-provider engineering tests do not grant that use. |
| Network/cloud deployment | **NO-GO** | B7v open risks include authenticated ingress/tenancy, proxy/DNS-rebinding and multi-worker review, quotas, and independent security sign-off. No deployment action occurred. |

The historical MS MARCO load flake and exact local-only B7v evidence are disclosed limitations; they do not excuse the candidate-verifier failures. Runtime index/database binaries were not rehashed. The worktree contains unrelated modifications and 111 tracked deletions; none should be swept into a future checkpoint.

**Proposed future staging scope only after remediation and a new approval review:** a new reviewed manifest and its complete reconstructible source/test/verifier package, restricted to the seven declared 5.1g candidate paths plus any explicitly reviewed integrity-test/packaging paths required by the repair. The present seven paths are listed in [candidate integrity review](candidate_integrity_review.md). No exact `git add` command is approved for the current failed candidate.
