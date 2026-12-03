# independent_eval_5_1y — independent evaluation package (Task 5.1y)

**2026-12-01 update:** The owner authorized preservation of the 28 missing
reviewer probe files. Their hash-verified development-only copies are in
`eval_datasets/dev_exposure_probes_5_1x/`; pass that directory with
`--exposure-copies-dir` when validating. The historical exposure inventory
and its owner-decision notes below remain unchanged. Independent questions,
reviewers, and the Part 10 execution tools are still pending.

**STATUS: PENDING — no independent human-written questions exist.**

Nothing in this repository may be entered here as independent. That includes every model-generated, model-assisted, template-generated or developer-authored question (the 5.1o–5.1x registries, the reworded set, the guard held-out set, the guard/scope variants, the 5.1y guard probes, the reviewer probe files and the Group 3 B7 batteries). Those sets may be run as labelled regression or diagnostics only. Every file in this package was prepared by the same model lineage that built the system; the package defines *how* an independent evaluation must be done. It is not evidence that the system generalises.

## What this is, in plain words

The system answers questions about company 10-K filings in two ways: the old `/query` box, and the workbench where the user confirms the company, year and task before anything runs. So far every test question was written by the people (and AI sessions) who built it. This package lets outside people write fresh questions, lets other outside people find the evidence in the filings and agree on the right answer, and then measures the system on those questions — with rules that stop builder-written or copied questions from sneaking in.

One open product question is handled without guessing: a question that asks for one value the system cannot look up exactly (e.g. a goodwill impairment charge) is today answered by a filtered narrative search on the old `/query` box (for a fiscal year inside the corpus, 1993–2020; a year outside it is refused as out of corpus and is not a task-choice row). Whether the user should instead be asked to choose the task is an open owner decision, so annotators label such rows `CONTRACT_TASK_CHOICE_PENDING`; they are scored in a separate table and left out of headline behaviour accuracy.

The workflow: custodian prepares an author packet → authors write questions → custodian assigns splits → two annotators label each question independently → an adjudicator settles disagreements and writes the gold label and gold spans → the validator checks everything → rows are frozen → operators run the system → two judges score each answer → results are reported per stratum with confidence intervals. Details: `PROTOCOL.md`.

**What exists and what does not.** This package contains the rules, the sheet templates, the schema, the exposure inventory and the validator (with its offset helper). The run harness, the XBRL fact extract, the citation-text extractor, the `chunk_uid` mapper and the retrieval analysis script are **NOT YET BUILT** (`PROTOCOL.md` Part 10); the steps that need them cannot run yet. Round 1 is expected to leave some rates at `INSUFFICIENT_N` (`PROTOCOL.md` step 5b).

## Files

| File | What it is |
|---|---|
| `README.md` | This overview. |
| `PROTOCOL.md` | The protocol for a non-implementer reviewer: roles, numbered steps, strata with targets and minimum denominators, recording rules, double annotation and adjudication, agreement statistics, anti-copying rule, split and contamination checks (with the list of exposed sets), expected labels per sub-type, scoring per stratum, reporting with Wilson intervals, the pre-registered retrieval comparison, the status rule, the tool list and a glossary. |
| `FIELD_DICTIONARY.md` | Every column of every sheet: name, type, allowed values, required or not, who fills it; the offset basis of evidence spans; and the table of every rule ID the validator can report (error or warning). |
| `templates/questions.csv` | Sheet 1, header only — one row per question (authors + custodian). |
| `templates/labels.csv` | Sheet 2A, header only — two annotator rows and one adjudicated row per question. |
| `templates/evidence_spans.csv` | Sheet 2B, header only — one row per evidence span (document id, body offsets, verbatim quote, SHA-256); the adjudicator's rows are the gold spans. |
| `templates/outputs_and_judgements.csv` | Sheet 3A, header only — one row per question × arm × run × judge. |
| `templates/claims.csv` | Sheet 3B, header only — one row per claim of an answer, per judge (the custodian fixes the claim list; judges label it). |
| `templates/adjudication_log.csv` | Sheet 4, header only — append-only log of every disagreement and its resolution. |
| `templates/roles.csv` | Sheet 5, header only — the custodian's code roster (person codes → private person keys, implementer flag, attestation). Real rosters are kept by the custodian, never committed. |
| `combined_row.schema.json` | JSON Schema (draft 2020-12) for one question with all its sheets combined, as the validator assembles it. |
| `exposed_sets.json` | Inventory of developer-exposed question sets (repo-relative paths, SHA-256, row counts, text fields; auto-discovery rules; the pinned company-name catalogue used for masking). Files that only ever existed outside the repository are recorded by SHA-256 only (no local path). The validator checks every question against all of them. |

Validator: `scripts/validate_independent_eval_5_1y.py`. Tests: `tests/test_independent_eval_5_1y_validator.py`.

The templates ship with header rows only. There is no example row: example text written by a builder could be mistaken for data. Rows whose `question_id` starts with `EXAMPLE-` are rejected unless the validator runs with `--allow-examples`, and even then they are never counted and block READY.

## Editing the sheets

- Use a plain-text editor or a CSV-aware editor that writes the file back unchanged. **Do not open and re-save the sheets in a spreadsheet program**: it rewrites `true` / `false` as `TRUE` / `FALSE`, reformats timestamps, may change the encoding and the line breaks inside quoted cells, and can drop leading zeros.
- Format: UTF-8, RFC 4180 CSV, one header row in the exact template order. A byte-order mark at the start of a sheet is tolerated. Booleans are lower-case `true` / `false`; lists are `|`-separated; quotes and answers are kept untrimmed, including line breaks inside a quoted cell.
- Evidence quotes are copied from the exported `.md` file, never from the offset helper's output (its JSON escapes non-ASCII characters as `\uXXXX`). For a multi-line quote the custodian puts the quote in a UTF-8 file and uses `--quote-file`: a leading byte-order mark is dropped, every other character counts, so the file must not end with a newline unless the newline is part of the quote.

## Running the validator

```
python scripts/validate_independent_eval_5_1y.py --data-dir <folder with the seven CSVs> --out <folder outside the repo>/report.json
python scripts/validate_independent_eval_5_1y.py --data-dir <custodian folder outside the repo> --context custodian --doc-text-dir <exported canonical texts> --exposure-copies-dir <preserved probe copies> --out <folder outside the repo>/report.json
python scripts/validate_independent_eval_5_1y.py --find-quote <exported canonical texts>/<cik>_<year>.md --quote "<verbatim text>"
python scripts/validate_independent_eval_5_1y.py --show-span <exported canonical texts>/<cik>_<year>.md <char_start> <char_end>
```

With no `--data-dir` it validates the empty templates and reports `PENDING` (exit 0).

**Reports go outside the repo.** A report contains the checked questions. `--out` is refused (exit 2) anywhere inside the repository, in both contexts, when it names one of the run's own input files (sheets, split manifest, exposed-sets manifest, schema, generic-terms list), and anywhere inside `--doc-text-dir` or an `--exposure-copies-dir` (their exported texts and preserved copies may be irreplaceable); paths are compared case-insensitively on Windows. In `--context custodian` the sheets themselves must also be outside the repository (blind rows are never committed). A report copied into an exposed location by hand is still recognised by its `validator_version` (starting with `independent_eval_5_1y_validator`) and never indexed as exposure (listed under `exposure.excluded_validator_reports`). Rule IDs in a report are explained in `FIELD_DICTIONARY.md` ("Rule IDs").

**Canonical texts and offsets (`--doc-text-dir`, `--find-quote`).** The validator refuses every path under `artifacts/` on purpose (the protected TEST split lives there), so the custodian first copies **only** the needed normalised files `artifacts/normalized_full/<phase_4_1_config_hash>/<cik>_<year>.md`, byte for byte, into a folder outside the repository, records the SHA-256 of each copy, and passes that folder as `--doc-text-dir` (PROTOCOL step 4a). Document ids are the corpus's own frontmatter `document_id` — `<cik>_<year>.htm`, `.txt` or `.html` (most pre-2002 filings are `.txt`) — and the canonical text of each is `<cik>_<year>.md` whatever the extension (a file named exactly after the document id is also accepted). `--find-quote` and `--show-span` print the file's frontmatter `document_id`: that is the id the span row records, and chunk ids (`<document_id>::chunk<n>`) use the same id. Offsets (`NORMALIZED_BODY_HALF_OPEN`) count Unicode characters (not bytes) of the document **body** exactly as the production chunker sees it: the file is decoded as UTF-8 with no newline translation and split by `parse_normalized_document` (`src/chunk/fixed_window.py`) with the full-corpus frontmatter keys; the YAML frontmatter is not counted; `char_end` is exclusive. Chunk offsets in the index use the same basis, so gold spans and retrieved chunks compare directly. The custodian runs the helper for the annotators: `--find-quote` (with `--quote` or `--quote-file`) prints `document_id`, `char_start`, `char_end`, `occurrences`, `span_unique_in_document`, `quote_sha256`, `quote_length` and `document_text_sha256` (the SHA-256 of the whole file) for a quote in one exported file (exit 0 when the quote occurs exactly once in the body, 1 otherwise, 2 when the file is refused or is not a normalised document); `--show-span` prints a recorded slice with the same fields.

**Exit codes.** 0 no rule failures (PENDING or READY) · 1 rule failures (FAIL) · 2 cannot verify (deny-listed path, split manifest missing or not matching the pinned TEST hash, missing sheet, a pinned exposed set or the pinned name catalogue missing or with a changed SHA-256, `--out` inside the repository, equal to an input or inside an input directory, custodian-context sheets inside the repository) · 3 `--require-ready` and status is not READY. `--allow-missing-exposure` matters only for a pinned exposed file or the pinned catalogue: with it, the run continues with contamination UNKNOWN and a `D1` warning. **Hash-only gaps never stop the run**, with or without the flag: each gives a `D1` warning and contamination UNKNOWN. `--exposure-copies-dir` (repeatable) supplies preserved copies of hash-only exposed files; they are matched by SHA-256 only.

**Open owner decision (exposure).** 28 of the 39 5.1x reviewer probe files have no copy in the repository (10 have byte-identical copies in `eval_datasets/guard_dev_probes_5_1y/raw/`, 1 is empty). They are listed by SHA-256 only. Until the owner either preserves copies (then pass them with `--exposure-copies-dir`) or formally accepts the gap, every run reports contamination UNKNOWN, no row can be FROZEN and the status stays PENDING. **Round 1 therefore cannot reach FROZEN until the owner rules on these 28 hash-only probe files.** Get that ruling, and build and review the Part 10 tools (run harness, XBRL fact extract, citation-text extractor, `chunk_uid` mapper, retrieval analysis), before recruiting authors.

Safety: offline; standard library only (plus `jsonschema` when installed, for the schema check), except that it imports two pure modules from `src` — `src.chunk.fixed_window` (for `parse_normalized_document`) and `src.normalize.edgar_markdown` (for the frontmatter key list), which do no I/O at import — so that offsets are counted with the chunker's own function rather than a copy. The protected TEST split is never opened: TEST company ids come only from the group ids in `results/phase_2_4_split_manifest.json`; per question the report gives only a count of TEST-side CIKs. Paths under `artifacts/`, the Phase 2.3 parent dataset, DuckDB files and LanceDB indexes are refused.

## What the validator does not check yet

- Rebuilding the expected workbench scope statement from the accepted task and comparing it (judges fill `scope_statement_check`).
- Numeric normalisation of answers: there is no tool; each judge applies PROTOCOL Part 6 by hand and fills `numeric_check`.
- Workbench behaviour: judges apply the workbench scoring table of PROTOCOL Part 4 (including its `WB_NO_OUTCOME` fallback); the validator recomputes behaviour only for ARM_LEGACY. Judge disagreements are not resolved by the validator: it proposes `OUTPUTS` / `CLAIMS` log entries, warns `J9` while one is missing and reconciles closed ones (PROTOCOL step 20).
- Revision history: that a rewrite came from the same author, and that `row_status` only moved forward (the sheets hold only the current revision; the custodian archives older label and span rows).
- Character-level span F1 between annotators (it reports unmatched spans by passage, not F1).
- Calibration is on developer data only. The anti-copy measures reproduce the draft numbers on 50 developer questions (SOFT-or-above 23/50, HARD 3/50; reworded 3/50 and 0/50). The near-duplicate thresholds (0.80 reject, 0.60 review) were never tuned; after the name-masking change, 6 of 50 deliberately reworded developer questions and 1 of 69 guard held-out cases reach 0.80 against the other exposed sets. The rule catches template copies, not paraphrases. Re-check all thresholds on the pilot batch (split `calibration`) before any blind run.
- Name masking uses registrant names of two or more words (catalogue plus names recorded in the exposed sets). One-word names are masked only when possessive or the row's own company; a few registrant names made of ordinary words (e.g. "Best Buy", "Community First") are masked wherever they occur, on both sides of the comparison.

## Blind data

Blind-split rows must never be committed to this repository. The custodian keeps them in a folder outside the repository and runs the validator in `--context custodian`, which refuses sheets stored inside the repository; in the default developer context any `split = blind` row is an error.
