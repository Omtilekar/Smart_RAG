# Task 4.B7u6 — Optional bounded parser comparison

**Optional research milestone, not a prerequisite for option A. Execute only after separate approval of the experiment, data and any model/dependency acquisition.** Depends on a usable A baseline, independent development/calibration labels, clean future blind evaluation and a documented user need for language assistance.

## Objective

Determine whether a joint local intent/span parser (B) or deterministic candidates plus a constrained local semantic parser (C) adds user utility over explicit task authoring. Do not assume a classifier/LLM wins, and do not repeat B3 with the same template labels.

## Experiment

- Freeze at most two parser candidates, baseline/ablation definitions, prompts/checkpoints/schema/catalogue hashes, training/calibration partitions, thresholds, utility weights and stopping rules before scoring.
- B predicts intent/spans/relations and links to the catalogue, with per-slot calibrated abstention. Verify cached backbone completeness/licenses before use; existing LR/rules remain baselines.
- C makes one bounded local constrained-output pass over catalogue candidate IDs and source spans. Include unknown/unsupported outputs; never invent authoritative IDs/tags. No tools, network, credentials, filesystem authority, retrieval backend or executor object is available to the parser. No paid fallback or retrying agent loop.
- Preserve unresolved second entities and temporal ambiguity. Recognizing arithmetic/comparison does not authorize implementing or executing them.
- Keep outputs advisory and reviewable through A. A deterministic validator and explicit authorized confirmation remain the sole path to the unchanged executor.

## Acceptance and artifacts

Report per-slot precision/coverage, dropped operands, quoted/operative distinctions, unsupported actions, utility/completion and group-aware uncertainty, not only route macro-F1 or JSON validity. Promotion requires positive lower 95% paired clustered utility difference against A, no observed critical scope/execution witness, useful predeclared coverage and no critical subgroup regression. For automatic prefill claims apply the independent emitted-group precision requirements in the evaluation protocol.

Measure B's p95 <=300 ms CPU and <=1 GiB incremental RAM target. Measure C's one-pass p95 <=2 s and <=2 GiB incremental VRAM target under simultaneous serving residency, or stop for a separately approved CPU budget. Report cold starts, truncation, decoder failures, total device memory and answer latency separately. Directory presence/parameter count is not evidence of fit.

Deliver an offline comparison, reproducible frozen artifacts and an adopt/stop decision; no integration or default switch without a separate approved handoff. B effort estimate 15–25 engineer-days, C 10–20, after data/assets; not both mandatory.

## Stop, risk and rollback

Stop on inadequate independent labels, missing licenses/assets, runtime limits, a hard witness, calibration leakage, or an improvement interval including zero. Keep option A and retire the experiment. Rollback simply removes/disables the proposer; no retriever/index/model-hash change, automatic execution, scope relaxation or protected TEST access is permitted.
