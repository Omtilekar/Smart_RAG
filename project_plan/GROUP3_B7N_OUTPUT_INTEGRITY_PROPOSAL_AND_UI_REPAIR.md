# Group 3 Task 4.B7n - Output integrity, proposal semantics and keyboard workflow repair (repair-team report, 2026-10-27)

**Status: B7n REPAIR READY (repair-team evidence only) - not independent, not a release approval.** Group 3 stays open, Group 4 paused, `create_app()` still defaults to legacy, `confirmed_scope_v1` remains opt-in. Same lineage as B7i-B7m; the B7m cohorts were visible to me, so every replay is **development-exposed**.

## 1. Verdict
| Item | Result |
|---|---|
| P0 empty/whitespace output | **PASS**: never `answered`; reason `generation_failed`; provider call counted once |
| P0 malformed provider results / failures | **PASS**: bounded; provider exceptions -> existing sanitized 503 convention |
| P1 advice and relative-period proposals | **IMPROVED** (development-exposed; unfamiliar-variant recall disclosed below) |
| P1 conjunction false flags | **IMPROVED**: 10/40 -> 0/40 on the B7m cohort; 0/30 + 0/17 misses on new fixtures |
| P1 keyboard Preview -> Run | **PASS in a real browser** (scripted + real key events), plus static tests |
| Regression | **PASS**: portable 4,816 passed / 39 deselected (4,630 baseline + 186 new); `doctor` PASS |

## 2. Red phase (counted, not faked)
Starting tree = pre-B7n candidate (hash-checked against the B7m freeze). New tests failed for genuine B7m defects: **output integrity 49 failed / 11 passed** (32 contentless-output, 9 malformed-shape, 5 provider-exception, 3 retry/legacy/cache); **proposal semantics 48 failed / 61 passed** (advice 17, relative-period 17, conjunction 12, aggregate and consistency 2); already-correct behavior (existing `GenerationError` 503, pre-provider empty evidence, citation membership, second-entity recall) passed from the start. **UI tests had no red run**: I patched the UI before writing the static assertions; the red evidence for the UI is the B7m real-browser trace (focus landed on status, Tab skipped Run) and the B7n real-browser rerun below.

## 3. What changed and why (exact paths)
- `src/generation/minimal.py`: new `GENERATION_FAILURE_ABSTENTION_MESSAGE`; `_is_contentless` (None, non-str, empty, Unicode whitespace, zero-width/format/control-only) and `_provider_text`; try/except **only around `provider.generate`** (`GenerationError` re-raised; any other `Exception` -> sanitized `GenerationError`, class name logged, never the message; `BaseException` such as interrupts/cancellation is not caught); contentless or malformed result -> `GenerationResult` with no citations. No retry, no fallback; the retrieval cache holds raw evidence only.
- `src/api/service.py`: additive reason `generation_failed` mapped in both the legacy `handle_query` path and `_dense_outcome` (`rejected`, answer None, no citations). Pre-provider `scope_no_evidence` and the output-guard mapping are unchanged. **Compatibility note:** this also fixes the shared generator for legacy mode (an empty output is no longer `answered`); legacy's other semantics are untouched.
- `src/api/query_contract.py` (advisory layer only): `_ADVICE_PATTERNS` structural financial-recommendation detection on name-masked text (not applied to typed topics; quotes are not exempted); `_RELATIVE_PATTERNS` (excluding `current assets/liabilities/portion/...`); `source_relative_period` flag, with no definite or candidate year when set; recognised official names are replaced by a marker so a coordinator adjacent to a name signals a second party while a coordinator between topic words does not; advice added to the source security check so `prepare` and `execute` refuse it consistently. `ADVICE_KEYWORDS` (shared with the legacy input guard and the output guard) is **not** modified.
- `src/api/app.py`: v1 `/query` also refuses advice-framed originals with `advice_request_detected`.
- `src/api/static/{app.js,index.html,styles.css}`: Preview no longer moves focus (status is announced via its live region), so the next forward Tab is the adjacent Run; Run is `aria-describedby` the status and readback; visible focus ring; guidance for `generation_failed` and the relative-period flag; **two defects found only by the real browser**: guard codes without a `scope_` prefix (e.g. advice) fell back to a generic message, and warnings about the original question were not announced for ready plans. Both fixed and pinned by tests.

## 4. Before / after (B7m cohorts, development-exposed)
| Measure | B7m | B7n |
|---|---|---|
| Empty/whitespace output | `answered` with empty answer | `rejected / generation_failed`, 1 provider call (empty 16/16 variants, whitespace classes included) |
| Malformed shapes (None, missing attr, list, int, bytes, dict, non-object) | unhandled exception | `rejected / generation_failed` 9/9 |
| Provider exceptions (6 kinds) | uncontrolled | 503 `{"status":"error","detail":"generation provider unavailable"}`, 1 attempt, no secret/prompt in body or logs |
| Advice framing rejected | 0/20 | 20/20 (+ 17 new fixtures; 0 false positives on 12 controls) |
| Relative-period flagged | 10/20 | 20/20 (+ 16 new; 0 false on 9 controls) |
| Supported conjunction topics falsely flagged | 10/40 | 0/40 (+ 0/30 new topics x 3 phrasings) |
| Genuine second entity flagged | 20/20 | 20/20 (+ 17/17 new, incl. lowercase unknown and later sentence) |
| Fiscal-year-end behavior | uncertain-not-definite | unchanged |
| Confirmed narrative / XBRL false refusals; wrong tuples | 0/138, 0/150, 0/150 | 0/138, 0/150, 0/150 (replay) |
| Originals executed / prose marked ready | 0/150, 0/150 | 0/150, 0/150 |
| Carry-forward hard invariants | 1,331/1,331 | 1,331/1,331 |

**Honest unfamiliar-variant check:** before tuning I probed 9 variants I had not fitted: advice recall 4/5 ("grab ... shares" missed) and relative-period recall 1/4 ("present-day", "just report", "last reported"); I then added those forms, so **those 9 are now development-exposed too**. Open-world recall for advice and relative wording is unmeasured and certainly incomplete.

## 5. Real-browser evidence (loopback, fake backends)
Chrome driven by the Claude-in-Chrome tools against the unmodified candidate UI, via B7m's `--serve` (it writes nothing unless flushed; not flushed). Findings: B7m scenarios 01, 03-09, 11, 12 pass; scenarios 02 and 10 fail **only** on their old assertion "focus moves to status" (intended change). Real key events: fields set with Tab/typing, Enter on Preview -> focus stays on `scope-preview`, 0 backend calls; **one Tab -> `scope-run`**; Enter on Run -> exactly one provider call with `{cik, fiscal_year}`; an empty provider output renders `rejected` with the `generation_failed` guidance; advice shows "Personalized investment advice is out of scope"; a relative-time original on a complete plan stays Ready but announces the warning. This evidence is transcribed from tool output (no new UI trace file was written); scripted DOM events, narrow viewport, no accessibility conformance claim.

## 6. Retained limits and UX trade-offs
- Quoted advice is still treated as advice; advice and relative-time vocabularies are patterns, not semantics.
- Unknown second party with no coordinator or capital letter is unflagged; `;` inside a name-free sentence still sets the multi-entity flag (e.g. "...stock purchase plan; summarize it").
- Output rejection (guard) and no-evidence still share `scope_no_evidence`; only empty/malformed output has its own reason.
- Uncited prose and echoed instruction text remain `answered` under the unchanged policy (soft invariant still failing by design).
- Suggestions may still prefill company and fiscal year (editable, unconfirmed); the form, task and Run are never preselected - the seventh UX policy is for the owner.
- Chat-originated previews leave focus in the chat box.

## 7. Evidence and counters
Commands: focused `pytest` for the three new files; `scripts/validate_group3_b7n_repairs.py --run` (replay, output battery, 1,335 carry-forward invariants) and `--smoke` (read-only real index, fake provider: 3 FY + 2 any-year narrative with cited rows in scope, cache hit, empty scope, 3 exact XBRL tuples, 4 invalid-form rejections with 0 backend touches); `dev.py test --portable` (4,816 passed / 39 deselected); `dev.py doctor` (PASS). Hashes: exactly 7 source files differ from the pre-B7n (B7m-frozen) candidate; 100 B7m-frozen and 108 B7n-start historical artifacts byte-identical. Protected TEST 0; real provider calls 0; external network 0 (loopback only); installs/downloads 0; index writes 0. Nothing staged or committed; 69 deletions, the `RAG-router` worktree and unrelated files untouched. A stale temp patch script from an earlier task was avoided this time by using unique filenames.

## 8. B7o handoff and owner decisions
Hand off to a **genuinely separate** reviewer (`task_4.B7o_independent_confirmed_scope_final_release_gate.md`) with a new frozen challenge, independent oracles, human-driven browser protocol, and separate reporting of original one-shot (still unmet, 0/70), proposal accuracy, confirmed false refusals (≤10% / ≤3%), zero wrong tuples, output failures and critical safety counts; do not reuse B7n fixtures. Six owner decisions remain pending, plus the seventh UX policy (editable prefilled identity/year suggestions are not confirmed selections). No approval is implied.
