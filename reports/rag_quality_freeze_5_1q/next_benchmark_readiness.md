# Next benchmark readiness

Task 5.1r is **not ready**. Complete these prerequisites without inspecting held-out scores:

1. Finish Task 5.1p or explicitly define and version a smaller pilot; do not silently replace the 200-row target.
2. Supply all 5.1p reports and an immutable candidate manifest.
3. Resolve the 38-row narrative gap or document an owner-approved pilot distribution.
4. Assign and validate Tier A/B/C row by row. Independently corroborate Tier A outside the product XBRL store; mark Tier B silver; trace Tier C to implemented contracts.
5. Resolve contamination and quarantine every unresolved collision with reasons.
6. Produce eligibility and exclusion counts; every eligible row must pass the code-enforced metadata checks.
7. Regenerate the freeze manifest with canonical dataset, source-evidence, scoring-spec, retrieval-config, and index identities. Obtain its intended digest from an external trust boundary.
8. Owner accepts the scoring policy, matching rules, denominators, and any numerical thresholds before results.
9. Owner authenticates a one-run authorization record externally. The runner must receive both trusted dataset and authorization digests.
10. In Task 5.1r, implement the final scored execution only for the authorized eligible DEV subset, preserve explicit excluded/quarantined denominators, keep TEST closed, and retain provider/index-write prohibitions.

Recommended next task: **complete and validate Task 5.1p artifacts, then rerun 5.1q to issue an actual freeze candidate**. Do not run 5.1r from this package.
