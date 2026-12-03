# Ground-truth protocol

Principle: truth comes from SEC source data and human-confirmed spans, never from a RAG or LLM answer, and never from two LLMs agreeing.

## Exact facts (category A)
1. Source: XBRL facts already governed by the truth contract (`src/eval/truth_contract.py`, `configs/eval_tags.yaml`: qtrs, period type, unit). Record `adsh` (accession), tag, `ddate`, `qtrs`, value, unit, scale.
2. An independent check against the filing's primary document (financial statements) by a human for **every** pilot A item (50): value, scale, period, entity.
3. Disputes: tag ambiguity (several concepts for "revenue"), restatements, and value differences between filing and XBRL are resolved by the adjudicator; the decision, evidence, and rationale are logged. If unresolved, the item is dropped, not guessed.

## Narrative (category B)
Required per item: the filing (CIK, FY, form, accession), the exact evidence span(s) (section item, page/offset, quoted text), an independently written 1–3 sentence reference answer from a human reading that span, and confirmation by a second reviewer that the span supports the reference. LLM-drafted candidates may be used only to *find* spans, and they are labeled `llm_assisted`; those rows need full human review. The 50 Phase 2 LLM-assisted narrative rows remain `pending_review` and are not gold.

## Conflict-resolution rules (fixed before scoring)
| Situation | Rule |
|---|---|
| Original vs amended filing (10-K vs 10-K/A) | Gold uses the filing named by the accession in the row; the amendment status is recorded; a system answer from the other version is a *wrong-filing* error (separate label, not a wrong-value error) |
| Multiple filings for one FY | Use the 10-K matching the validator's selected accession; if the corpus holds duplicates, the item records both and either is accepted only if the values agree |
| FY vs calendar year | Use the filing's own fiscal-year-end metadata; record `fiscal_year_basis`; 52/53-week years noted |
| Units/scale (USD vs thousands/millions) | Normalize to base units with explicit `scale`; the comparison is in base units |
| Several XBRL tags for similar concepts | Only registry-enabled tags are gold; others make the question category F/E (unsupported tag) |
| Contradictory or incomplete excerpts | Item is marked `disputed` and excluded until adjudicated |

## Evidence mapping
Gold evidence is defined at filing + span level first; chunk IDs are derived later by mapping spans onto the frozen chunk schema (`chunk_schema_version 2`, config `ba99e2f7…`) with a script whose output is itself reviewed. Never derive gold from the retriever's top result.

## Review and independence
Two reviewers per item (or one reviewer + adjudication for high-risk items), recorded by code. Author-of-system sessions (including any Codex/Claude session) can draft and QA but are **not** independent human financial reviewers. Frozen after sign-off: dataset, evidence, and rubric versions; any later change creates v2.
