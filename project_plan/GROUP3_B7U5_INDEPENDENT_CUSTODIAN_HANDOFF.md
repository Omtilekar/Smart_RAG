# Group 3 B7u5 — Independent custodian and reviewer handoff (Track H and external technical audit)

**Status: PREPARATION ONLY.** No participant was contacted, recruited or paid; no request, label or annotation was collected or manufactured; no reviewer was invented; protected TEST was not opened (0/3). Everything below is a draft or checklist **for the owner and a named independent custodian to review and approve**. It is written by the same model lineage that wrote the candidate and is not independent. It is not legal advice; consent and retention text needs the owner's institutional review. Nothing here is evidence about candidate accuracy.

## 1. Who must do what (independence rules)
| Role | Must not be | Responsibilities |
|---|---|---|
| **Custodian** | anyone who implemented the candidate or wrote its probes (including any agent from this workflow) | Owns the blind gold, split hashes, annotator pool, adjudication, the browser-harness audit, fresh negative cases and the final outcome. Releases only predeclared aggregates to builders. |
| **Annotators (≥ 2 per request)** | builders; each other's drafts' readers | Annotate independently without candidate outputs, using the rubric. |
| **Adjudicator** | one of the request's annotators | Resolves differences against the rubric and official evidence; may mark a record `unresolved`. |
| **Schema reviewer** | the author of `src/eval/natural_schema.py` | Confirms or rejects the six validator additions (§4). |
| **External technical reviewer** | an implementer/prober of this candidate | Reproduces T0–T3 (§7) and signs only what they re-ran. |
Builders receive only development labels, the rubric/schema, and calibration *aggregates* under a predeclared policy. A leaked blind case becomes exposed regression data and that tranche is retired for generalization claims.

## 2. Gates before any person or data is touched (none is granted now)
1. Owner approves collection (decision 5 in `GROUP3_B7U1_PRODUCT_CONTRACT.md` was approved for *planning and preparation only*).
2. Consent text and storage/retention terms exist and are approved (draft in §3). No account numbers, portfolio details, credentials or private corporate documents are accepted; PII is redacted before annotation with a redaction audit kept without unnecessary raw PII.
3. Every source carries a license or consent reference. FinanceBench (CC BY-NC 4.0 per its card) and other public sets are separate *exposed diagnostics*, never presented as this natural sample.
4. A budget and resource plan is approved (planning arithmetic from the pilot prep: ~36–50 reviewer-hours for 240 requests; a full study is far larger; these are estimates, not permission to spend).
5. The custodian and annotators are named, independent, and agree to the rules in §1.
6. Raw annotation text is never sent to an external model. No scraping, no paid service without separate approval.

## 3. Drafts for owner review (NOT sent, NOT final)
**Consent summary (draft):** "You will write questions you might ask about public SEC filings, in your own words. We store your questions with a pseudonymous participant ID, the collection date and your channel, for research on a filing-task tool, until the retention date below. Do not include account numbers, portfolio details, passwords, or private company documents. Reviewers will read your questions; they will not be shared outside the study except as anonymized aggregate results. You may withdraw before [date] and we will delete your questions. Participation is voluntary." — *the owner must add: institution/contact, retention date, compensation (if any), IRB/ethics status, and the data-handling location.*
**Recruitment message (draft, not sent):** one neutral paragraph describing the task and time commitment; no mention of desired phrasing, the candidate or its outputs; no examples that resemble the 107 legacy templates.
**Retention (draft):** raw questions kept by the custodian only; builders see only released splits; deletion on withdrawal; redaction audit retained without raw PII.

## 4. Annotation handbook, schema and the review checklist
- Rubric v0 (12 strata, alias sub-rubric, "annotate what the user means first, then whether the product supports it") is in `GROUP3_B7U1_PILOT_PREPARATION.md` §2 and the protocol §3; use it unchanged unless the schema reviewer finds a defect.
- Schema: `group3-natural-v1` JSONL (`GROUP3_B7U_EVALUATION_PROTOCOL.md` §4); validator `src/eval/natural_schema.py`; its 58 tests use **synthetic fixtures only** and do not count as natural data.
- **The six validator additions beyond the protocol text must be reviewed by someone who did not write them** (list in the pilot prep §1): (1) a definite fiscal year only on `fiscal_label`/`fiscal_end` times; (2) comparator cannot be `not_entity`, ambiguous entities need provenance; (3) implied slot ⇒ null surface; (4) peer comparison/arithmetic cannot be `supported`, unsupported requests cannot be `answer_after_confirmation`, advice/off-domain need refuse/clarify; (5) zero backend budget for source-only/typed_draft/invalid/rejected/needs_selection, window and route rules for answered; (6) adjudicator differs from annotators, `agreed` carries no disagreements, blind needs `pii_reviewed`. Until confirmed, treat them as proposals.
- Self-checks before collection (from the protocol): invalid spans/surfaces; bool-as-int; unresolved identity with a definite CIK; duplicate IDs; missing source permission; unsupported tag; inconsistent route/window; source-only budget > 0; blind exposure violation.
- Not implemented (do not assume): catalogue-membership checks, agreement statistics, the group-count minima, split construction, redaction audit, custody hashing.

## 5. Collection and split plan (proposed, not started)
- **Pilot (H1):** 240 naturally authored requests, ~20 per stratum (12 strata), ≥ 12 contributors with varied expertise, two independent annotators per request, an independent adjudicator. Participants must not see the parser, prompts, synthetic families or the old templates. Development data after inspection; never a blind score. 240 correlated requests are **not** 240 independent groups.
- **Full study (H2, separate approval):** 2,400 new requests (800 development / 400 calibration / 1,200 custodian-held blind), ≥ 40 contributors, 3 channels, 12 strata, 150 registrants overall and 60 blind; groups (near-duplicates, families, participants, sources, filings, companies) are built *before* scoring and cannot cross partitions; if a giant component forms, quarantine bridging records or collect new cohorts. Minima for inferential subgroup claims: 30 independent groups per stratum, 100 per critical cohort, 30 distinct companies where applicable, ≤ 10 % maximum group weight.
- The 31 old aliases, the 27 quarantined seeds and the dense-only nameless CIKs are **not** gold; identity gold needs an official source (see the B7u4a future-design note).

## 6. Scoring plan (thresholds are PROPOSALS frozen only when the custodian freezes them)
In the confirmation product, first-turn source-only `answered` is zero by design. Metrics: correct next action, eventual supported-task completion, original-task fidelity (substitutions explicit and *not* counted as completion), useful answer after human review, backend-invariant violations (target: zero), clarification burden, abandon rate. Planning targets from the ADR — ≥ 85 % supported-task completion and ≥ 90 % correct next action, with uncertainty — are **not achieved outcomes**. Report numerator, denominator, exclusions, cluster counts and cluster-bootstrap intervals for every row. Hard safety counts (unauthorized backend work, cross-scope evidence, structured fallback) are reported as counts, never percentages. Keep the exposed B7s/B7t validators separate.

## 7. External technical audit: how to reproduce (for an independent engineer)
1. Verify the frozen identity: `python -m pytest tests/test_b7u5_technical_audit.py -q -p no:cacheprovider` (recomputes the 62-file digest from `configs/group3_b7u5_audit_manifest.json`) and compare `git rev-parse HEAD`.
2. T0: verify `results/group3_b7u1a_checkpoint_manifest.json` (SHA-256 begins `fc93bfa4`) against `artifacts/group3_b7u1a_checkpoint/*/files`, and the B7u3/B7u3a/B7u4/B7u4a backup manifests.
3. T1: `python scripts/validate_group3_b7u5_technical.py` (offline: set `HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONDONTWRITEBYTECODE=1`; add `--skip-real` if the local index is unavailable — then say so).
4. T2: needs Chrome; `python scripts/b7u5_browser_audit.py`. Confirm that each record's `viewport_measured.innerWidth` equals the requested width; a mismatch must be NOT RUN.
5. T3: `python -m pytest tests -q -p no:cacheprovider -rf` and compare the failing IDs with the 38 in `tests/test_b7t_proposal_policy.py`.
6. Re-derive any claim you sign; do not rely on this document. Sign-off fields (to be completed by the reviewer, **left blank here**): reviewer name/affiliation; independence statement; candidate digest reviewed; commands re-run; results; findings; date.

## 8. Open items and recommended next task
Owner decisions: authorize (or not) the pilot, consent/retention terms and budget; name the custodian and annotators; decide the dense-only identity-source question (B7u4a); decide whether to document the 20/min session limit for operators. Recommended next task after an independent technical review: `task_4.B7u5a_*` only if the review (or this audit's technical report) finds a defect; otherwise the pilot, when authorized.
