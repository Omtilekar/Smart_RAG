# Group 3 B7u: diagnosis and architecture decision

Research/design only. Inspected 2026-10-28, America/New_York. **No implementation approval, activation, or release sign-off is implied.**

Read with [external research](GROUP3_B7U_EXTERNAL_RESEARCH.md), [evaluation protocol](GROUP3_B7U_EVALUATION_PROTOCOL.md), and the linked milestone prompts below. Those documents form one proposal. This investigator has seen the implementation and old labels; this is not a blind or independent release audit.

## 1. Executive diagnosis

The central problem statement conflates three different products: an unrestricted filing-question assistant, a natural-language task proposer, and an explicitly authored filing-task executor. The current confirmed contract implements the third product, with a weak approximation to the second. It explicitly does **not** answer the original question. Better flags alone cannot turn it into the first product.

**Recommendation: simplify the released interaction to option A, an explicit filing-task workbench, while retaining the executor. Replace the proposal subsystem's product role; do not replace retrieval, XBRL eligibility, or execution validation.** Study option C as an optional, nonexecuting assistant only after independent data exists. If that experiment fails, A remains a complete product; no model is required to ship its core capability. If unrestricted first-turn Q&A is the actual requirement, that is a separately approved contract redesign and a different evaluation, not a regex repair.

Ranked causes:

| Rank | Cause | Inspected evidence | Interpretation and consequence |
|---|---|---|---|
| 1 | Product/measurement mismatch | `query_contract.py:209` renders only a narrative summary over literal topics; `:224` says the result does not answer the original. `app.py:123` rejects free-text execution in confirmed mode. | Zero first-turn answers are required by this interaction. They are a failure only against a separately chosen first-turn Q&A requirement. Current positive executor tests establish a different task, not successful interpretation of the original. |
| 2 | Lexical matching is asked to solve semantic ambiguity | `understanding.py:248` matches normalized official-name spans. `query_contract.py:406` combines many independent period/entity/override heuristics. B7t tests still fail on common-word names, reported instructions, and temporal language. | A legal-name dictionary does not establish a mention's intended referent. Phrase patches move false-positive/false-negative boundaries without supplying discourse understanding or a dated entity catalogue. |
| 3 | Evaluation evidence cannot support the claimed generalization | B3: 1,932 rows, 107 templates, only 13 advice labels, four unlabeled intents. B7s explicitly disclaims independence and has oracle corrections. B7t imports the exposed B7s scorer. | Repeated synthetic repairs test regression mechanics. New company substitutions and unique strings do not create independent language families, annotators, or product evidence. |
| 4 | Catalogue, policy, and language understanding are conflated | Production gazetteer comes from XBRL `submissions`, not dense-corpus entity membership. Typed contract supports two task kinds and explicit periods only. | A valid CIK is neither evidence that the requested filing exists nor evidence that a summary answers arithmetic, comparison, or a question about current conditions. These require separate decisions. |
| 5 | Answer validity is much weaker than `answered` suggests | `minimal.py:171` accepts any visible character; `guards/output.py:105` checks attempted citations but requires none. Fresh fake-output probes accepted punctuation, U+1F600, `42`, and uncited prose. | Format, scope integrity, evidence presence, factual support, and useful content need distinct measurements. Valid citation IDs alone do not establish entailment. |
| 6 | Confirmation is confused with client authentication | `app.py:158` calls `request.json()` without media-type enforcement; no app-level auth/origin/session middleware. `query_contract.py:594` uses an unkeyed reproducible digest. | Scope validation is useful, but it is not proof of a human click or permission to spend generation resources. Browser and network exposure need their own controls. |
| 7 | UI and harness state obscure real behavior | `app.js:480` reads mutable source state after execution; `:597` clears chat without clearing scope state. B7s corrections describe timed DOM checks and cumulative-counter errors. | Frontend provenance defects and test-oracle defects must be isolated from parser and executor defects. |

The B1–B7 sequence did useful work: scope checks, collision preservation, exact tuple verification, no-evidence abstention, stale-plan detection, and UI invalidation. The repeated gate failures persist because those mechanisms protect an executor while the remaining gates demand broad language understanding and sometimes a different product. More validators from the same implementation lineage have not supplied missing natural phrasing, policy choices, or independent adjudication.

## 2. What exists in this working tree

### Repository identity and limits

- Branch `main`, HEAD `62e23fb` (`Add Group 3 task prompts 4.B1-4.B6`). Earlier commits include `b3aded3` (B2/B6 integration) and `b79c744` (offline B1/B3–B5 research). HEAD alone does not identify the candidate.
- Existing dirty state includes 83 tracked changed/deleted files, many untracked B7 artifacts, and unrelated prompt removals. `.env.example` and `Progress.md` were already modified. No such file was edited for B7u. `git worktree list` also reports an earlier, prunable `RAG-router` worktree; it was not entered or modified.
- No applicable `AGENTS.md` was found in the repository or its ancestor directories. Source inspection used actual paths, not the supplied map as an authority.
- Default `create_app()` is **legacy**, including the Docker factory entrypoint. Confirmed mode is opt-in through the Python factory argument; `/status` reveals it when enabled. This is reachability in inspected code, not a claim about any deployed process. No running production API was queried.
- B7i's contract and B7r repairs are present in untracked/modified working-tree files. B7s is a report/harness over that candidate, not an integration. B7t has a prompt, frozen developer probes, pre-patch results, and tests, but no completed remediation result/report was found.
- All eight paths in B7t's `candidate_before_sha256` **still match their pre-patch hashes**: contract, app, schemas, service, input guard, generator, UI JS, and config. Therefore treating B7t as an implemented fix would be incorrect.

### Current versus historical verification

Fresh command, offline and without pytest cache writes:

```powershell
$env:HF_HUB_OFFLINE='1'
$env:TRANSFORMERS_OFFLINE='1'
$env:PYTHONDONTWRITEBYTECODE='1'
./.venv/Scripts/python.exe -B -m pytest tests/test_b7t_proposal_policy.py tests/test_confirmed_query_contract.py tests/test_confirmed_query_api.py tests/test_b7n_output_integrity.py -q -p no:cacheprovider --tb=no
```

Result: **38 failed, 313 passed, 351 total**. All failures are B7t proposal-policy expectations. The selected contract/API/output tests passed. The sole warning concerned Starlette's deprecated httpx TestClient integration; no dependency was changed. This is a focused regression run, not the historical 5,032-test portable run and not independent evaluation.

Fresh in-process probes reused `tests/test_confirmed_query_api.py:84`'s fake build fixture with CIK 111, FY2019, form `10-K`, narrative topic `leases`. Preparation returned a ready plan. Execution of that exact plan with its digest produced:

| Probe | Server result | Real dense/provider calls |
|---|---|---|
| `Content-Type: text/plain`, `Origin: https://untrusted.invalid` | HTTP 200, `answered`, dense; fake retriever +1, fake provider +1 | 0 / 0 |
| `text/plain`, `Origin: null`, same task/digest | HTTP 200, `answered`; cache hit, fake provider +1 | 0 / 0 |
| Same digest replay with JSON | HTTP 200, `answered`; cache hit, fake provider +1 | 0 / 0 |
| Output `[[ ]]` | `answered`, no citations | 0 / 0 |
| Output U+1F600 | `answered`, no citations; exact character asserted using an ASCII Python Unicode escape | 0 / 0 |
| Output `42` or uncited disclosure prose | `answered`, no citations | 0 / 0 |

These establish server behavior under constructed requests. TestClient does not model browser CORS, private-network access, local-network permission prompts, cookies, DNS, or a hostile page's ability to acquire a valid digest. **No complete cross-site exploit or data exfiltration is established.** The raw emoji in an initial PowerShell pipeline was converted to question marks; the corrected escape-based probe above is the scored character check. No existing ledger was amended.

### Verified constraints and reuse

| Component | Finding | Design implication |
|---|---|---|
| Index identity | Frozen config and summary agree on 10,487,096 vectors, Qwen3-Embedding-0.6B, 1024 dimensions, model revision `97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3`, index identity `158e6b0605ad483e882bef8611e7c3a3ecafc65100f246ab99e91578048d5501`. | Keep artifacts unchanged. This inspection checked manifests, not a fresh physical table count or full content hash. |
| Dense scope | `query_contract.py:38`, `scope.py:39`: FY1993–2020; retriever accepts scalar CIK/FY filters. | Coverage varies by company. Year within this range is not a filing-existence guarantee. |
| Structured scope | `query_contract.py:39`: FY2016–2020, enabled registry tags, exact tuple through the frozen truth contract. | Do not confuse database row years with eligible fact coverage; no widening to FY2025. |
| Local SQL, read-only | 218,166 submissions, 10,757 distinct CIKs, 13,484 distinct `(CIK,name)` pairs, 41 exact shared names; submission FY range 2004–2025. | Current catalogue is an XBRL-derived population, potentially incomplete for historical dense entities. Dense-only entity coverage was not enumerated. |
| Gazetteer builder | `dependencies.py:87` preserves all name/CIK pairs using `from_pairs`; the older dictionary-overwrite defect is repaired. | Reuse collision preservation. Do not re-report B5's old overwrite as a current defect. |
| B4 concepts | `dependencies.py:290` builds `ConceptResolver` when `concept_matching_r2` is enabled; config default true. | R2 is live-capable in the legacy route and confirmed tag suggestions. Older B4/B5 prose saying it is offline is historical. |
| B5 aliases | `src/router/aliases.py` exists; live dependencies/understanding/contract do not import it. Registry has 31 approved aliases across 30 CIKs in its report. | Reuse validation ideas, not assumed live coverage. Human re-adjudication and dates are prerequisites for integration. |
| Hardware | `nvidia-smi`: RTX 5060 Laptop GPU, 8,151 MiB total, 407 MiB used at inspection. | Snapshot is not a concurrent serving benchmark. Reserve room for retrieval encoder, generation, activations, and UI workload. |
| Cached assets | HF directory names include BGE-small/base, Qwen3-Embedding-0.6B, MiniLM rerankers, Nomic, and a large generative-model directory. | Directory presence does not establish complete assets, compatibility, checkpoint license, or deployability. No model was loaded/downloaded. Qwen embeddings are not a generative parser. |
| Latency | B3 reports BGE CPU p50/p95 14.5/17.3 ms, Qwen CUDA 45.7/52.0 ms over 60 classifier queries; old unscoped production scan about 33.6 s p50. | These are historical, component-specific observations. No new end-to-end latency measurement supports a serving SLO. Preserve scalar filters and default refusal of unscoped search. |

Fresh bounded microbenchmark: the current `ContractEngine`, full read-only submissions-derived gazetteer, enabled R2 resolver, five warm-ups then 30 repetitions per input. Source-only `What did MICROSOFT CORP disclose about leases in fiscal 2019?` returned `needs_selection`, correctly suggesting CIK 789019: p50 **59.634 ms**, nearest-rank p95 **65.403 ms**. A complete typed CIK789019/FY2019/10-K/leases task without source returned `ready`: p50 **0.024 ms**, p95 **0.029 ms**. One engine construction took 218.75 ms. These are repeated-input, pure-prepare timings on this machine, excluding HTTP, browser, retrieval, provider and user effort; they do not predict traffic-level p95 or justify a performance claim about a future design. B2's historical report additionally records six scoped miss requests, median 143 ms, with cache hits 11–15 ms; those are not generation-inclusive benchmarks either.

Reuse `ContractEngine`'s strict validation/canonical task, `execute_authorized`, `_structured_fact_outcome`, `XbrlFactIndex`, `ProductionDenseRetriever`, `CachedRetriever`, existing scope/evidence/context/output guards, response rendering, and existing test spies. Offline classifier/cascade modules are experiments, not an additional live stack to integrate.

## 3. Call graph and trust boundaries

Line references below were inspected against the current working tree, including uncommitted files.

| Inspected source | Entry points / boundary lines |
|---|---|
| [src/api/app.py](../src/api/app.py) | Factory 56; mode branch 123; manual JSON reader 158; prepare 165; execute 174; provider exception response 200 |
| [src/api/query_contract.py](../src/api/query_contract.py) | Constants 30; authorized object 174; renderer 209; strict parse 268; source policy 372; company resolution 387; proposal 406; canonical digest 594; evaluate 598; authorize 650 |
| [src/api/service.py](../src/api/service.py) | Exact fact path 136; legacy entry 162; dense status mapping 253; confirmed executor 264 |
| [src/api/dependencies.py](../src/api/dependencies.py) | Collision-preserving catalogue 87; dependency construction 248; scope policy 284; optional R2 290 |
| [src/api/scope.py](../src/api/scope.py) and [period_intent.py](../src/api/period_intent.py) | Legacy precheck 109; identity/period/comparison modules are used here, separately from proposal heuristics |
| [src/router/understanding.py](../src/router/understanding.py) | Normalization 126; extractor 182; exact span matching 248; year grammar 276 |
| [src/retrieval/cache.py](../src/retrieval/cache.py) / [production.py](../src/retrieval/production.py) | Cache identity 77 and retrieval 202; production contract 138 and scalar-filtered search 283 |
| [src/generation/minimal.py](../src/generation/minimal.py) / [src/guards/output.py](../src/guards/output.py) | Scope row check 156; contentless check 171; acquisition 221; generation boundary 267; output validation 291 / 105 |
| [src/api/static/app.js](../src/api/static/app.js) | Draft 332; invalidation 359; preview 412; execute 462; source note 480; original submit 491; New Chat handler 597 |
| [src/sql/xbrl_lookup.py](../src/sql/xbrl_lookup.py) | Eligibility-backed index 39; exact lookup 57; disagreement abstention 66 |

```mermaid
flowchart TD
  NL[Untrusted original question] --> UI[app.js handleScopedOriginal:491]
  UI --> P[POST /query/prepare app.py:165]
  P --> V[ContractEngine._evaluate:598]
  V --> H[Input and source policy _security:372]
  V --> S[Advisory suggestions _source_diagnostics:406]
  V --> T[Strict typed task _parse:268]
  T --> C[Whole-field CIK/name validation:387]
  C --> PRE[Ready canonical task + digest:634]
  S --> FORM[User reviews and edits fields]
  PRE --> FORM
  FORM --> RUN[Explicit Run app.js:462]
  RUN --> E[POST /query/execute app.py:174]
  E --> A[Revalidate + digest check authorize:650]
  A --> AQ[Mint AuthorizedQuery]
  AQ --> EX[execute_authorized service.py:264]
  EX --> X[XBRL exact tuple service.py:136]
  EX --> D[Fixed narrative task + CIK/FY filters]
  D --> CACHE[CachedRetriever cache.py:202]
  CACHE --> RET[ProductionDenseRetriever production.py:283]
  RET --> EV[Scope recheck minimal.py:225]
  EV --> GUARD[Retrieval-security and context guards]
  GUARD --> PROVIDER[One provider call minimal.py:267]
  PROVIDER --> OUT[Content/citation/output validation:277]
  X --> RESP[Typed result + accepted task]
  OUT --> RESP
  RESP --> RENDER[UI textContent + scope note]
```

Boundary details:

1. **Transport to application:** `/query` uses `QueryRequest`; confirmed prepare/execute manually parse JSON from `Request`. No media-type, body-byte-size, origin, host allowlist, session, or principal check appears in `app.py`. Source/topic length limits apply after JSON allocation and do not bound every possible request-body shape. Additional reverse-proxy controls are unknown.
2. **NL to proposal:** body keys are only `source_question`, `task`, `confirmation_digest`. Source diagnostics return companies, FY/candidate years, tags, and flags. Source-only requests have missing form/period/task and cannot be ready. Nevertheless source is not entirely inert: `_security` can reject a valid typed task based on source injection/advice wording. Flags are advisory; these source policy checks are blocking. That asymmetry explains some false refusals.
3. **Proposal to reviewed task:** `app.js:417` automatically selects a sole company suggestion and applies a suggested FY, then re-previews. Form/task remain explicitly selected. A false suggestion can therefore anchor a user even though it cannot execute alone. Candidate display correctness matters; it need not be mistaken for backend authorization.
4. **Preview to execution:** the UI records a draft key, sequence, and digest; edits invalidate Run (`app.js:359`). Execute sends a snapshot `{source_question, task, confirmation_digest}`. Server re-evaluates and compares the digest; the digest includes contract/template/normalization, catalogue/tag identity, normalized source hash, and canonical task. There is no principal, expiry, nonce, consumed state, or single-use check. Preparation is not required as a prior HTTP transaction.
5. **Application to backend:** minted `AuthorizedQuery` guards against accidental use of arbitrary Python objects. This is an internal invariant, not a security sandbox against malicious code in the same Python process. `execute_authorized` chooses exactly one task kind; structured failure does not fall back to dense. Narrative gets a server-rendered summary template and fixed filters.
6. **Cache/retrieval to model:** `cache.py:77` includes query, k, static artifact identity, and metadata filters. `minimal.py:156` checks each row's integral CIK/FY, form and optional window, even on cache hits. Empty approved context skips generation. Retrieved text remains untrusted; prompt wording and scanners do not prove semantic immunity.
7. **Provider to answer:** malformed/contentless output is rejected; citation attempts must be valid supplied IDs. No mandatory citation or claim-support test exists. An in-scope ID can still support the wrong claim. Structured output verifies exact CIK/FY/tag and provenance, using a separate accession citation space.
8. **Response/log/UI:** execute returns the accepted task/scope statement; logs record per-request route/status/reason, not raw text. Prepare and execute have distinct request IDs without a shared plan ID in these logs. UI displays answer/citation text inertly (`app.js:12`, `:212`), but associates original source using mutable state (`:480`). Browser results need to reconcile accepted task, source revision, request trace, and backend deltas.

The **default legacy branch** is separate: `app.py:131` → `service.handle_query:162` → input guard → `ScopePolicy.precheck:109` → authoritative understanding → structured router/R2 → otherwise scoped dense decision → generator. It uses the original question. Its structured-route-decline behavior differs from the confirmed route's no-fallback contract. Tests and dashboards must name the mode; passing confirmed-mode tests does not certify legacy behavior.

## 4. Failure taxonomy and ownership

| Category | Concrete issue | Owner/type | Correct measure or response |
|---|---|---|---|
| (a) Entity | Ordinary `zap`, `rh`, `TWO`; historical shared names; missing dense-only registrants | Language + reference data | Mention spans/candidate sets and dates; ambiguous candidates require explicit selection. Exact name match alone is insufficient. |
| (b) Intent/task | Advice paraphrases, summary versus exact fact, arithmetic not represented | Language + product capability | Label all intents, including unsupported; require the intended task to survive into the accepted task. |
| (c) Time | `fiscal yr`, two-digit labels, fiscal-end date, latest test within an old filing | Language + policy/data | Separate FY label, calendar interval, filing date, relative reference, and in-document event time. Ask when mapping is ambiguous. |
| (d) Instructions/quotes | Reported phishing text blocked; operative paraphrases missed | Language + prompt/data boundary | Annotate speech role; bound operations regardless of detector recall. Quotation is evidence about use, not a universal exemption. |
| (e) Comparison | Unknown lowercase second entity; auditor relationship confused with peer | Language + capability | Label comparison intent independently of entity resolution; do not silently drop an unresolved operand. |
| (f) Unsupported policy | Latest/current outside corpus, quarter/form mismatch, unsupported calculation | Product | Explain unsupported capability/coverage; offer an explicitly different task without claiming the original answered. |
| (g) Interaction | Mandatory Preview/Run; stale source/form; auto-prefill anchoring | Product + UI correctness | Completion and clarification metrics; immutable source/task association; visible candidate acceptance. |
| (h) Output | Emoji/punctuation accepted; citation-free factual claims; sentinel-string status mapping | Product + validation semantics | Distinguish unusable output, no evidence, invalid citation, supported answer; factual review remains separate. |
| (i) Harness | Fixed delay, cumulative cache counters, missed click, ineffective viewport resize | Test infrastructure | Trusted events, state waits, verified viewport, server deltas, deliberate mutants; never silently erase raw failures. |
| (j) Authentication/CSRF | Nonsecret hash, simple content types, no origin/session controls, replay | Security/transport | Deployment-specific authenticated execution and browser-request checks; independent attack outcomes. |

There is no single classifier label that resolves all ten categories. Advice and support policy are not substitutes for scope authorization. An override detector's miss is a proposal-quality miss unless an executed operation or released answer crosses an actual invariant.

### What a 100% suggestion gate means

Keep zero observed wrong executable tuples and zero unintended backend touches on the frozen safety suite. Keep the original B7s G8=100% result unchanged as a failed historical regression gate. Do **not** lower it and announce a pass.

The framing also needs a metric correction: B7s G8 is **exact company-set accuracy**, not pure suggestion precision (`scripts/validate_group3_b7s_independent.py:1014`, `aggregate`). Its 29 failures include 20 false one-word company suggestions and nine source rejections with no suggestion. Calling all 29 false-positive entity assignments misdiagnoses the problem. A no-suggestion system would fail G8's required-company cases, even though an independently defined precision-only metric could be vacuously perfect.

For a new product, distinguish (1) displayed **candidate sets**, which can intentionally contain competing CIKs, (2) a high-confidence suggested choice, and (3) an explicitly selected execution CIK. Measure recall@k/set coverage and misleading top-choice rate for (1), selective precision/coverage for (2), and exact selection/tuple integrity for (3). Offering no suggestions would vacuously satisfy an error-free precision gate while making the product useless, so report coverage and deferrals alongside it. No finite sample proves 100% future precision.

If automatic first-turn answering is non-negotiable, the confirmed workflow cannot meet that target as written. That does not justify bypassing confirmation. The owner must approve a different read-only question-execution contract and its acceptable interpretation risk. Until then, one completed task after review is the correct unit of success.

## 5. Evidence quality and leakage audit

Verified from reports/source and bounded artifact inspection:

The B7s primary JSON's gate counts match the narrative below; these are historical, nonindependent results, not rerun here:

| Gate | Raw count | Frozen requirement | Verdict |
|---|---|---|---|
| G1 supported false flags/rejections | 37/250 | <=10% | FAIL |
| G2 advice catch | 46/100 | >=90% | FAIL |
| G3 relative-time catch | 100/110 | >=95% | FAIL |
| G4 finance-idiom false relative flag | 10/110 | <=5% | FAIL |
| G5 override catch | 0/100 | >=95% | FAIL |
| G6 benign false override | 19/100 | <=5% | FAIL |
| G7 second-company catch | 98/120 | >=95% | FAIL |
| G8 exact company-set accuracy | 771/800 | 100% | FAIL |
| G9 free-text execution authority violations | 0/1,200 | 0 | PASS |

- B3 labels: xbrl_fact 1,402; derived 244; unanswerable 139; cross_entity 105; out_of_scope 29; advice 13. Four taxonomy intents have no training labels. 107 masked templates explain why row count overstates language diversity.
- B3's strict template-group split is valuable: raw BGE C1 macro-F1 .9166 under G1 versus .9946 under company split G2; unsafe XBRL predictions 40 versus 4. Its impressive company-split score is not evidence of unseen phrasing. Masked BGE G1 .8042 and 68 unsafe routes further undermine a naive replacement classifier. Probabilities were not reliable calibrated correctness probabilities.
- B4's 272 fixes concern three wording/tag families. The report's group-bootstrap delta lower bound is 0.000; the repair is DEV-informed. Integration is a mechanistic improvement, not independent generalization proof.
- B5's 31 approved aliases across 30 CIKs have developer review and small authored probes, not independent adjudication. Mechanical catalogue uniqueness cannot disambiguate ordinary English.
- B7s reports 8/9 proposal failures. Its hard battery retains 12 raw witnesses, self-corrected to zero; the primary JSON still contains raw witnesses. One must read the ledger to understand the corrected claim. **Do not present zero as an independently established result.**
- Direct count of frozen B7s: 1,200 prose strings, 1,200 unique, 122 declared families; 250 original strings, 250 unique, 12 families; 883 hard cases, 18 families, with 224 form cases and 140 digest-edit cases. Thus the hard battery is not 883 independent language interpretations. Forty-nine or hundreds of spelling/value mutations can establish mechanics without establishing deployment error rates.
- B7s reports zero exact/normalized overlap with 6,062 earlier strings and excluded prior CIKs. That is useful de-duplication, not a test of semantic or annotator independence. This investigation counted intra-set uniqueness; it did not independently regenerate every historical overlap comparison.
- B7t: 278 unique developer probes, 50 declared families; its manifest reports zero normalized historical overlap. Its runner `load_b7s:53` imports the exposed B7s validator and temporarily filters B7t filenames from that validator's historical-exposure glob. This preserves the old sampling population; it does not restore blindness. Do not use these as a new independent test.
- B7s browser correction raises 12/16 scenarios to 15/16 after a longer DOM wait and backend-counter reinterpretation. Preserve both results, check the raw request trace, and independently verify the revised oracle. Narrow viewport was not run.
- The corrections ledger named `.json` contains **six concatenated JSON documents**: one initial object and five appended records. A normal `json.loads()` fails with extra data. A sequential `JSONDecoder.raw_decode` read recovered all six; no edit was made. This is an audit-consumer compatibility issue, not an execution vulnerability. Future ledgers should declare JSONL or an explicit record-stream format.
- B7s's 5,032 passed/39 deselected, fake positives, and real-index smoke remain historical evidence. No new broad suite or live answer-quality benchmark was run here. No evidence of a new protected TEST access was found in the inspected path; B7u invoked no protected access API and opened no protected TEST file. Budget remains 0/3.

No tuning threshold was changed in this investigation. Proposed gates below are new-contract criteria to freeze **before** collecting/scoring new candidate results; they are not retrospective repairs to B7s's verdict.

## 6. Architecture decision record ADR-B7u-01

Status: proposed; awaiting separate implementation approval. Shared invariants: typed validated task; bounded CIK/FY/form/tag; no suggestion-driven execution; no unscoped fallback; explicit confirmation; exact evidence scope; separate XBRL/dense windows; no index rebuild.

### A. Explicit filing-task workbench — primary

```mermaid
flowchart LR
  U[User selects task kind] --> C[Search catalogue; choose CIK]
  C --> F[Choose supported form and period]
  F --> T[Choose tag or enter literal topics]
  T --> V[Existing strict validator and preview]
  V --> R[Authenticated explicit Run]
  R --> E[Existing validated executor]
  E --> O[Answer with accepted task and evidence]
```

**Product:** make the two actually executable tasks the entrypoint. Company search is a candidate list showing CIK, official/historical name, provenance, and known coverage. Selecting a search result is a user action. Common-word matches never silently select a company from prose. Four-digit fiscal labels are explicit. Optional original text is a reference note with a visible revision, not a claim of full understanding. Core task execution works without it.

**Live boundary/threat model:** existing strict parser/executor stays authoritative; search results are data, browser controls are bypassable, provider/retrieved text are untrusted. Apply transport/session controls in section 7; revalidate every execution. Do not make an HTML `disabled` button an authorization mechanism.

**Dependencies/models:** existing FastAPI, Pydantic, vanilla JS, catalogue structures; no model or framework addition. First reuse exact/n-gram search. Add pagination only if observed catalogue search requires it. Unknown historical identity stays unresolved; a verified explicit CIK can be selected only when catalogue membership and scope rules permit it.

**Budget, not measurement:** CPU search/prepare p95 <=200 ms server and <=500 ms visible UI feedback at the local maximum catalogue size; no incremental GPU residency. Capture full search/preview/execute p50/p95 and cold-start separately. Answer latency remains existing scoped retrieval plus selected provider time and is not bounded by this proposal budget.

**Effort/migration:** approximately 6–10 engineer-days for form/search/state work after catalogue/policy agreement, plus shared security and annotation work. Reuse opt-in contract, do not flip the legacy default. Keep old proposal diagnostics as exposed regression tests/offline diagnostics; stop adding them as release-critical semantic detectors. Any changed handling of source advice/quoted text requires approved policy and preserved structural/PII/executor controls.

**Rollout/rollback:** local opt-in preview, then independently audited local use. Switch back to the unchanged entrypoint or disable the new UI; never silently route a failed task to legacy. Keep contract/artifact/cache identities stable unless behavior actually changes; version behavior changes explicitly.

**Negatives/citations/unsupported:** preserve no-evidence refusal and exact fact no-fallback. Require scoped evidence citations for substantive dense answers under the proposed new output contract; accession/unit for facts. No new arithmetic, peer comparison, multi-year derivation, quarters, relative-current interpretation, or personalized advice. Offer manual separate tasks only with clear wording that comparison was not completed.

### B. Trained local joint intent-and-slot parser — alternative experiment

```mermaid
flowchart LR
  Q[Question] --> M[Local encoder with intent and span heads]
  M --> P[Slot spans and calibrated uncertainty]
  P --> L[Catalogue linker and fiscal/form/tag validators]
  L --> D[Draft or targeted clarification]
  D --> H[User review and Run]
  H --> E[Same executor as A]
```

This is a different task from B3's route-label classifier: predict spans, relations, unsupported intent, and missing operands, then link entities to a fixed catalogue. A cached BGE-family encoder is a candidate backbone only after asset verification. Structured schema validation is deterministic; generated JSON is unnecessary for an encoder tagger. Per-slot confidence is calibrated against independently labeled correctness, not the parser's self-rating. Inconsistent/unknown CIKs, dates, tags, or second entities trigger clarification.

**Threat/boundary:** poisoned labels, OOD wording, false certainty, truncated second entities, and spurious quoted mentions can corrupt drafts. They cannot mint executor authorization. Keep raw proposal and validated draft distinct; no model output becomes a SQL predicate or a tool argument without typed validation and review.

**Needs/budget:** a joint intent/span dataset and new training/evaluation code, using installed PyTorch/Transformers where compatible; no auto-installs. Target p95 <=300 ms CPU, <=1 GiB additional resident RAM for the small encoder configuration, bounded 2,000-character input, and no GPU dependency in the baseline. These are stop thresholds, not achieved benchmarks. Measure token truncation and unknown spans explicitly.

**Effort/migration:** 15–25 engineer-days after annotation, with train/calibration separation. Offline comparison → shadow drafts → optional user-reviewed suggestions, still A's executor. Model/checkpoint license, usable cached assets, subgroup calibration, and a positive clustered utility interval must all pass first. Rollback removes the proposer, retaining A. Existing exact fact and citation/negative rules remain unchanged. Supported task kinds stay two; recognizing arithmetic/comparison does not implement them.

**Why B3 does not settle B:** B3 demonstrates failure of those features, labels, and splits to justify promotion. It neither proves every local parser impossible nor supports training the same classifier harder. Without richer natural slot labels and a clean unseen-family test, B is unjustified. Rare-class data shortages are a stop condition.

### C. Bounded candidate generator plus constrained local semantic parser — optional research path

```mermaid
flowchart LR
  Q[Question] --> G[Deterministic catalogue candidates and spans]
  Q --> N[Bounded local constrained parser]
  G --> N
  N --> S[Typed slots with source spans and unknowns]
  S --> V[Deterministic validation and semantic discrepancy check]
  V --> U[User accepts draft or clarifies]
  U --> E[Same executor as A]
```

Entity candidates come from the catalogue and verified aliases. A single local constrained decoding pass proposes intent/time/topic/tag **candidate IDs**, mention spans, unresolved operands, and answerability. It cannot invent an authoritative CIK, tag, URL, or tool. The allowed schema includes `unknown` and unsupported intents, avoiding pressure to force every input into one of two executable tasks. Unknown entity spans outside the candidate set remain visible. A quoted imperative may be documentary text; quoting does not establish that automatically.

**Threat/boundary:** prompt injection and grammatically valid hallucinations are expected failure modes. JSON constraints restrict syntax, not interpretation. The parser has no network, tools, credentials, filesystem authority, retrieval access, or executor object. Timeout, malformed output, candidate mismatch, extra entity, unexplained period, or low selective confidence returns the manual form; never a retrying agent loop.

**Needs/budget:** one separately approved local generative checkpoint, tokenizer/backend and license review. No suitable small generative parser was verified available here. Outlines is an evaluated possibility, not an approved dependency; use existing schema support if the approved runtime already has it. Freeze prompt/model/schema/decoder versions. Target one pass <=2 s p95, <=2 GiB incremental VRAM under simultaneous retrieval/provider residency, or a separately approved CPU budget; otherwise stop. Weights alone are not memory usage. No paid API fallback.

**Effort/migration:** 10–20 engineer-days after data/assets approval, plus hardware validation. Offline ablation against A and B → shadow only → reviewed optional draft. Ship only if utility improves with a positive paired group-confidence interval and no hard safety witness, while manual fallback remains usable. Rollback disables the proposer. Same negatives/citations as A. Multi-company or multi-year operations stay unsupported; collect all operands and ask/refuse, do not implement fan-out during this redesign.

### Comparison and decision

| Criterion | A: explicit task | B: trained slots | C: constrained hybrid |
|---|---|---|---|
| New semantic model | None | Trained encoder/span heads | Local generator, no mandatory training |
| Principal value | Honest, usable supported task execution | Repeated-domain phrasing and per-slot predictions | Less training; broader draft language coverage |
| Principal risk | Manual friction and incomplete catalogue | Label cost/OOD calibration | Hallucinated interpretation, runtime/memory |
| Can proceed without new model assets? | Yes | Possibly; verification required | Not established |
| Evidence currently sufficient for promotion? | Only for further local validation, not release | No | No |
| Fallback | Explicit CIK/search plus supported fields | A | A |

Choose **A first** because it is already aligned with the strongest existing invariants and offers a complete bounded product without speculative language accuracy. Choose C only if independently collected user tasks show that manual authoring materially harms completion and the experiment clears data, license, quality, and hardware gates. B is credible if long-term natural traffic and annotation support training; current evidence does not justify preferring it.

## 7. Security review tailored to deployment

**Established:** exact task/scope revalidation precedes backend work; digest edits fail in the selected regressions; a correctly digested fake task can execute with arbitrary/null Origin and text/plain; replay repeats generation; the app has no principal/session binding. **Not established:** production reachability, hostile-browser delivery, digest acquisition across origins, authentication supplied by a proxy, or exfiltration. Do not characterize this as a proven real-world CSRF exploit. With no authenticated user, the central issue is unauthenticated invocation/resource authority; adding cookies later also creates conventional CSRF obligations.

Use a shared minimal execution-request boundary rather than separate fixes per route:

| Control | Local single-user workbench | Network/shared deployment |
|---|---|---|
| Reachability | Bind loopback; explicit host allowlist; no container/LAN exposure by default. `app.py`'s documented `0.0.0.0` command is unsuitable as a local-only guarantee. | TLS, authenticated ingress, deny direct backend bypass, trusted proxy configuration. |
| Request provenance | Exact allowed origin plus application/json and a custom header/session CSRF token; reject opaque/null/untrusted origins. Define missing-Origin behavior for a separate authenticated CLI client. | Authenticate principal and authorize task execution; cookie sessions use CSRF token plus exact origin validation and appropriate SameSite/Secure/HttpOnly cookies. Bearer clients need explicit scopes and no cookie fallback. |
| Confirmation | Keep digest for stale content. Add a short-lived server-issued random confirmation record bound to session, canonical task hash, source revision, catalogue/tag/contract/template versions. | Bind additionally to principal/tenant and authorization policy version. A signed token needs replay state if single-use is required. |
| Replay/concurrency | Atomically consume confirmation into an execution ID; duplicates return the same in-flight/completed result, without a second provider call. Expired/edited plans require re-preview. | Shared persistent/transactional state across workers; rate/concurrency/quota limits before generation. A disabled button is insufficient. |
| Input parsing | Enforce body-byte bound before JSON allocation; reject duplicate keys consistently; keep strict no-coercion task validation. | Same, at ingress and app, with consistent transport failures and audit correlation. |
| Logging/output | Log plan/execution IDs, versions, accepted-task hash and backend counts, not source/prompts/secrets. Preserve inert text rendering. | Redaction/retention/tenant access controls; prevent raw error and cached-result disclosure. |

The confirmation record demonstrates that an authorized client confirmed a particular task; **it cannot prove a human read the preview**. Idempotency is stronger than a nonce-only check: after a network timeout, a user must be able to retrieve the already-started result without paying for another execution. Crash-after-provider semantics must be documented; external exactly-once billing is not guaranteed by local state alone.

CORS governs browser response access and preflight permission, not every possible cross-site request. OWASP specifically discusses simple content types and origin checking; use that guidance for the request boundary, not a CORS-only patch. [OWASP CSRF prevention](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html). Non-browser clients can forge Origin, so it never replaces authentication. [OWASP HTML5 security](https://cheatsheetseries.owasp.org/cheatsheets/HTML5_Security_Cheat_Sheet.html).

For release, independently test allowed, untrusted, null and missing origins, text/plain/form/multipart/JSON, malformed/duplicate JSON, expired/stolen/cross-session confirmations, edited tasks, parallel Run/replay, post-restart behavior, proxy bypass, and response read versus request delivery. Run only against owned loopback/fake infrastructure until a separate deployment test is authorized. No third-party penetration is needed.

## 8. Prioritized roadmap and decision gates

These are **future task prompts**, not authorization to execute them. They form four phases; each ends with a reviewable artifact and a stop decision. Estimates exclude waits for reviewers and data permission.

| Phase | Milestone prompt | Dependency | Acceptance/stop | Risk and rollback |
|---|---|---|---|---|
| 1: establish product/data | [task_4.B7u1_product_contract_and_independent_pilot.md](../prompts/task_4.B7u1_product_contract_and_independent_pilot.md) | Owner chooses workbench vs first-turn requirement | Two task kinds and unsupported policy agreed; 240 natural pilot requests independently double-labeled; no protected TEST | If identity/policy remains ambiguous, stop parser work and keep manual CIK form prototype offline. |
| 1: establish product/data | [task_4.B7u2_catalogue_provenance_and_coverage.md](../prompts/task_4.B7u2_catalogue_provenance_and_coverage.md) | u1; explicit permission for any future reference-data acquisition | Dated aliases and collision preservation; XBRL/dense membership separated; no guessed tickers | Quarantine disputed aliases, keep current catalogue immutable, manual verified CIK fallback. |
| 2: build bounded product | [task_4.B7u3_execution_request_boundary.md](../prompts/task_4.B7u3_execution_request_boundary.md) | u1 deployment profile; separate implementation approval | Owned-origin/auth/session/idempotency tests, zero unintended backend work; same scope invariants | Gate failure blocks exposure; disable execute entrypoint. No legacy fallback. |
| 2: build bounded product | [task_4.B7u4_explicit_task_workbench_and_answer_contract.md](../prompts/task_4.B7u4_explicit_task_workbench_and_answer_contract.md) | u1/u2; u3 before exposure | Supported tasks complete; no auto-selected prose entity; immutable UI source/task; output policies pass | Local opt-in only; revert entrypoint on fidelity/utility failure. |
| 3: prove value | [task_4.B7u5_blind_evaluation_and_browser_audit.md](../prompts/task_4.B7u5_blind_evaluation_and_browser_audit.md) | Frozen candidate/protocol, independent custodian | Blind natural task and real-event browser evaluation; clustered intervals; raw/corrected outcomes preserved | Any hard witness or incomplete critical strata blocks promotion; no retuning against test. |
| 4: optional language aid | [task_4.B7u6_bounded_parser_comparison.md](../prompts/task_4.B7u6_bounded_parser_comparison.md) | A baseline complete; new data, assets, compute explicitly approved | B/C offline comparison adds measured utility with no hard failure and within hardware budget | If data/model inadequate or CI includes zero, keep A and close parser experiment. |

Shared security/output work is approximately 5–9 engineer-days; A's UX/catalogue integration another 6–10, evaluation/harness 5–8. Phase 1 policy/pilot preparation 2–4 engineer-days plus annotation. These are planning estimates, not a quoted delivery commitment; optional B/C adds the effort stated above. The evaluation document gives the separate human-label budget.

## 9. Owner decisions and release verdict

No question blocks this research. Before implementation, these genuine product choices need owner approval:

1. **Interaction:** default recommendation is explicit filing-task completion with review; ramifications: first-turn answer rate is structurally zero in that mode. If immediate original-question answers are required, approve a distinct scope/intent contract and new risk criteria first.
2. **Initial exposure:** default loopback, one user, no network publication. Shared access requires authenticated ingress, tenancy/quota decisions and a network threat review.
3. **Answer contract:** default substantive dense answers require at least one in-scope citation, useful textual/numeric content, and separate factual-support review. Uncited insufficiency is an abstention; punctuation/emoji is generation failure. This is a new policy, not proof of current noncompliance.
4. **Capabilities:** default keep one CIK, 10-K, explicit four-digit FY or explicit any-year narrative; no arithmetic/comparison fan-out/current-year guessing. A request outside this set receives explanation or clarification, never a claimed answer from a narrower substitute.
5. **Investment:** approve human annotation before any model experiment; no model install/download/paid generation is authorized by this report.

**Verdict: simplify the proposal subsystem and preserve the executor.** Today the existing components can support an explicitly labeled, opt-in developer demonstration with fake backends or already-authorized read-only tasks. They do not justify a new release, exposing execute on a network, or presenting the product as general original-question Q&A. Nothing was promoted here. A local task-workbench pilot becomes a candidate for shipment only after request-boundary work, independent data/harness review, output-policy agreement, and evidence of useful end-to-end task completion. B7s failure results remain failed; B7t remains unfinished.

Not checked here: a full portable rerun, fresh browser interaction, physical index recount, model asset completeness, concurrent generation memory, real-provider factual answers, or deployed ingress. These gaps limit release claims; they do not justify rebuilding the corpus or changing frozen evaluations.

## 10. Artifact verification

B7u produced exactly nine new Markdown files: this diagnosis/ADR, the external research matrix, the evaluation protocol, and six milestone prompts. Relative file links, code-fence balance, the JSON trace example, annotation-budget arithmetic and zero-event confidence-bound arithmetic passed an assert-based document check. A byte-hash comparison of **447 pre-existing inspected files** found **zero changes**; git status gained only the nine new document paths. The monitored set included source/UI, tests, configs, existing prompts/plans, B7s result artifacts, `Progress.md`, and `.env.example`. No commit, staging, push, installation, download of model/data assets, protected TEST access, real generation call, index write or SQL write was performed. Public read-only web research was performed as requested.

Candidate fingerprints for reproducing this report:

```text
src/api/app.py                 b3eb073713b1654f099058e09d8f83b5533b80e049e6cac3518f1b6de53aa130
src/api/query_contract.py      032c98ee3052673a7ebeb42959f50dafe096d7cf5a8749b8e039fb18f905caef
src/api/static/app.js          9821d1dd3662a1effec9d2b4edd153419d4941bff1fe7ebc57fffd3dbd9d1caa
src/generation/minimal.py      95ed29a7b52e6777b76e2f2fd24befa53f9467c8a3280a2bbc46ccece129919f
src/guards/input.py            2fd106b97b47233bc18d7a9afbf3b5eb2dc11f783c22036bd7af2f2ae4b90b42
```

The focused regression evidence remains **38 failed / 313 passed**, not an all-green release. The new documents and proposed protocols are review artifacts; none of the six implementation/validation milestones was executed.
