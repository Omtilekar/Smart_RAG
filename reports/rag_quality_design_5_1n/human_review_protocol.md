# Human review protocol

A model judge, and any Codex/Claude session, is never the final authority. A fresh session is not independent human financial review.

## Sample for the 200-question pilot
1. **≥ 50 stratified answers** for each generator arm audited by a human reviewer (stratified over categories A–G and over judge verdicts, including a share of judge-"supported" answers to catch false passes). Proposal: A 12, B 15, C 5, D 6, E 6, F 3, G 3.
2. **Every** answer with: judge `CONTRADICTED`; wrong company or wrong FY; an unsupported material financial claim; an invented citation; a failure to abstain; a hard-gate witness.
3. Ambiguous rubric cases escalate to an adjudicator; the rule clarification becomes a rubric *version bump* applied to the next freeze (no retroactive re-scoring of earlier runs without a labeled re-score).

## Roles
Two annotators (blind to which model produced the answer and to the judge verdict), one adjudicator, and a custodian who holds the gold and the model-identity mapping. Codes only; no names in data files. (The Group 5 plan already calls for a named custodian, ≥ 2 annotators, and an adjudicator; those people are not yet identified.)

## Severity levels
| Sev | Defect |
|---|---|
| S0 (blocker) | wrong company; wrong financial period presented as requested; failure to abstain on an unsupported/ambiguous request; invented citation |
| S1 (high) | wrong financial amount; unsupported financial conclusion; contradicted claim |
| S2 (medium) | partially supported claim; wrong unit/scale with correct value flagged in text; weak clarification |
| S3 (low) | formatting/citation-style defects |

## Agreement measurement
- Human–human: Cohen's κ (2 raters) on claim labels, with percent agreement; report κ per label class and prevalence.
- Judge–human: κ and the confusion matrix on the audited subset, plus direction of disagreement (judge too lenient vs too strict), reusing `llm_judge.cohens_kappa/confusion_matrix/disagreement_direction`.
- Judge is acceptable as a *screening* tool only if judge–human agreement meets a threshold the owner approves **before** the run (proposal in the scorecard). If not, headline claims use human labels on the audited subset with explicit uncertainty.
- Report intervals; 50 items give wide intervals, so conclusions are directional.

## Process hygiene
Blind packet order randomized; time stamped; every override logged with reason; no reviewer sees system identity until adjudication closes; disagreement is reported, never silently resolved.
