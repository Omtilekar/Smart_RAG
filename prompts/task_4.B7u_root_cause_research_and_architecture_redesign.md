# Task 4.B7u — Root-Cause Investigation, External Implementation Research, and Group 3 Redesign Proposal

## Role
You are **GPT-6 Astra**, acting as a principal RAG architect, safety engineer, and independent research investigator. Your task is to **understand why Group 3 keeps failing quality/release gates, investigate the actual repository and earlier approaches, study credible external implementations and datasets, and deliver an evidence-backed solution plan**. Do not merely write another list of regexes or accept previous agents' conclusions as facts. Challenge the framing, architecture, evaluation assumptions, and product requirements.

**This task is research/design first. Do not implement or integrate fixes until the user separately approves a plan.** You may write disposable, read-only diagnostic scripts in a safe temporary directory if available, but do not alter production code, frozen evaluations, or data. Report limits of your environment honestly; if you cannot access `C:\Om\Codes\RAG`, ask for a repository snapshot or use connected repo tools rather than pretending to have inspected it. If a tool is available, inspect the files before making recommendations. Use browsing for primary-source research and cite URLs, dates, licenses, and relevant code paths.

## User's actual problem
The Production RAG system answers SEC filing questions. The earlier engineering phases built a 10,487,096-row production LanceDB dense index using Qwen3-Embedding-0.6B (1024-d), plus a separate structured XBRL path, citation integrity, safety guards, caching and FastAPI. Group 3 was supposed to make question understanding, company/year scoping, and routing usable and safe. After many incremental tasks (B1–B7s, then a B7t remediation prompt), **the system still has excellent execution gating but weak natural-language proposal quality and zero first-turn answers under the confirmed-task workflow**. The user wants a fundamentally sound way forward, informed by prior implementations and real datasets, not endless patches.

Known reports to **verify** rather than assume:
- B1 deterministic query understanding; B2 live CIK/FY metadata filtering with fail-closed refusals, historical 10-K dense corpus FY1993–2020; XBRL path has separate coverage and constraints.
- B3 on 1,932 template-generated DEV questions: frozen rules macro-F1 .8871, no ML candidate passed unsafe XBRL routing and group-aware generalization gates. Templates: 107 masked templates. No protected TEST used. Unlabeled intents exist.
- B4 offline R2 concept matcher fixes 272 DEV false XBRL refusals, but the improvement was informed by DEV and 95% CI lower bound includes zero; not independent evidence of generalization.
- B5 curated company aliases: 31 approved across 30 CIKs, no independent adjudication; official-name collisions; false matches in ordinary English; incomplete second-company recognition.
- B7s self-audit (not independent): hard safety passed on tested cases, but **8/9 proposal quality gates failed**. G1 wrong flags 37/250 (>10%); G2 advice catch 46/100 (<90%); G3 relative-time catch 100/110 (<95%); G4 finance-idiom false relative detection 10/110 (>5%); G5 override recognition 0/100 (<95%); G6 benign/quoted override false positives 19/100 (>5%); G7 second-company catch 98/120 (<95%); G8 exact company suggestion 771/800 (<100%); G9 free-text executable 0/1,200 (pass). Original first-turn supported Q&A 0/250 due to confirmation workflow. Browser probes find stale original-question display and weak override recognition; punctuation/emoji-only generated text displayed as answered. Plain-text request endpoint / digest authentication concerns were raised; exploitability not yet established.
- Prior B7s testing includes some self-adjudicated corrections and harness bugs. Avoid claiming independently established pass/fail where evidence is self-labeled.
- Tests at B7s: portable 5,032 passed, 39 deselected; protected TEST 0/3, no paid calls, no index rebuild. Existing Git state is complex; avoid assumptions.

## Investigation phase A — Establish the reality of the repo
1. Inspect actual branch, commit, working tree, docs, source files and tests. Treat `Progress.md` as a narrative, not executable truth. Locate B7i/B7r/B7s/B7t implementations and reports; identify which code is **actually live** and which is only proposed/offline. Identify relevant files by search rather than inventing paths.
2. Trace the complete data/control flow for: free-form input -> proposal -> preview -> user confirmation -> canonical structured task -> execution (structured XBRL or scoped dense) -> provider -> validation -> UI render. Track request bodies, state transitions, trust boundaries, and any discrepancies between UI, API, route and server logs.
3. Build a **failure taxonomy** separating (a) incorrect entity resolution, (b) task/intent detection, (c) time semantics, (d) instructions vs quoted content, (e) comparison scope, (f) unsupported-question policy, (g) interaction/confirmation UX, (h) output-validation semantics, (i) browser harness/flaky selectors, (j) security/authentication/CSRF. Show which are product-policy problems versus model-understanding problems versus security bugs.
4. Identify whether the hard 100%-precision-on-suggestions requirement or the confirmation flow makes first-turn success impossible by design. Separate safety of **proposals** from authorization of **execution**. Explain how to preserve security while improving usability. Do not merely weaken safety thresholds to claim success.
5. Audit for test leakage, synthetic-template dependence, contaminated challenge sets, duplicated probes, selection effects, test harness oracle errors, and post-hoc threshold changes. Quantify where possible; do not extrapolate from small or self-authored samples.
6. Find existing modules/components that could be reused rather than implementing more competing routing stacks. Check actual cost/latency/memory constraints (RTX 5060 8GB, locally cached models, no unapproved paid calls) and compatibility with separate SEC XBRL vs dense 10-K coverage windows.

## Investigation phase B — Research prior art and open source
Search current public repositories, official docs, conference/academic papers, benchmark datasets, and production postmortems. **Browse GitHub source code and issue/discussion histories**, not just product landing pages or promotional summaries. Search for implementations that solve similar problems:
- finance/SEC filings QA and RAG: FinanceBench, FinQA, ConvFinQA, TAT-QA, SEC/EDGAR XBRL, financial QA agent pipelines; assess whether labels and tasks truly match this project's query types and avoid claiming datasets contain company-CIK gold if they do not.
- schema-constrained semantic parsing / slot filling / entity linking: structured query forms, intent+slots, constrained JSON outputs, confidence-based selective prediction, abstention, exact and alias matching, entity name collision resolution, multi-entity queries, temporal normalization and financial-fiscal years.
- safe tool routing/orchestration: explicit permissioned tool use, structured validators, user-confirmation UX, separating untrusted NL suggestions from trusted executed actions; practices in semantic routers, tool-calling frameworks and guarded RAG.
- browser-to-API security: origins, content types, CORS versus CSRF, same-site cookies, authentication, replay, one-time confirm tokens and threat models. Do not assume a CORS setting alone prevents cross-site *requests*.
- useful candidate ecosystems (investigate relevance, do not assume endorsement): Haystack, LlamaIndex, LangChain/LangGraph, DSPy, Guardrails AI, Outlines, Instructor/Pydantic structured output, Microsoft Presidio, Duckling/HeidelTime/dateparser, spaCy EntityRuler, GLiNER, Hugging Face token classification and SetFit; SEC company reference data and aliases. Seek lean, maintainable design rather than framework sprawl.
- comparative failure evidence: what failed on similar financial question routing tasks, especially precision of company mention recognition, quoted text / prompt-injection boundaries, out-of-distribution queries, and underrepresented class labels.

For **at least 8 substantive implementations/papers/datasets across at least 4 distinct organizations**, compile an evidence matrix: URL; repository commit/tag or release/date; exact relevant implementation path/API/algorithm; task/dataset; evaluation methodology and split quality; reported metrics (and what they really mean); license; maintenance status; deployment requirements; security caveats; relevance to this repo; adopt/adapt/reject decision. Distinguish datasets from implementation code and research papers. If a source is inaccessible or evidence is missing, label unverified. Explicitly check latest revisions, avoid citing stale docs as current facts.

## Investigation phase C — Competing architectures, not patch ideas
Generate at least **three genuinely different** viable approaches, for example:
- A. Deterministic schema/task form with improved search/selection UI, independently validated entity catalogue, exact verified CIK, explicit user disambiguation; proposal flags treated as hints, not safety controls.
- B. Small local structured intent+slot parser with calibrated selective abstention, enforced schema, per-slot provenance and independent validated executor; no automatic execution of user text.
- C. A bounded hybrid: high-precision deterministic entity candidate generator + constrained parser/LLM for intent/slots + explicit validation/confirmation + safe executor, with deliberate multi-company refusal or explicit bounded fan-out.
You may propose better alternatives based on evidence. **Do not automatically recommend LLM or classifier**; weigh cost, hallucination, risk, data, latency, operational complexity and explain what can truly be tested. Reconcile why B3 classifiers failed on template-generated data and whether different training labels, task formulation, out-of-distribution evaluation or a no-training design would change the result.

For each option include: architecture diagram (Mermaid or text), live path boundaries, threat model, dependency/model needs, runtime latency budget, development effort, migration plan, reversible rollout, negative-answer and citation behavior, and what capabilities remain unsupported.

## Investigation phase D — Dataset and evaluation redesign
Create an executable-quality experimental plan that can distinguish a real solution from overfitting. Address:
- Independent human-labelled, natural user phrasing, not just 107 synthetic templates; sourcing choices and licensing/PII restrictions.
- Task taxonomy: structured facts, narrative QA, derived arithmetic, multi-company/multi-year questions, ambiguous references, unknown/legacy registrants, quoted text, prompt injection, advice, out-of-scope, relative periods and fiscal-vs-calendar dates; mark unsupported intents explicitly.
- Ground truth at **slot level**: intent, CIK candidates and confidence, fiscal year, form, XBRL tag, comparison cue, supported/unsupported reason, expected action (answer, ask clarification, refuse, abstain). Separate retrieval evidence/citations from intent accuracy.
- Company aliases with provenance, shared historical names, date-sensitive mapping, corpus membership, and collisions. Do not infer tickers from SEC names without authoritative sources.
- Split by semantic templates, company, source and time, plus a held-out **blind** test with a separate reviewer, ensuring test content isn't used to tune. Reuse existing frozen DEV/B7s only as regression sets, not as proof of generalization. Protected TEST budget remains 0/3 unless user explicitly authorizes use.
- Compare baselines against new methods under fixed thresholds: false executable rate (must remain zero on challenge suite), wrong CIK/tag/year, second-entity false narrowing, supported-task coverage, deferrals, clarification success, first-turn and end-to-end completion, utility, ECE/calibration, p50/p95 latency including UI/API, security attack outcomes. Provide confidence intervals with correct clustering and minimum group counts; no single-template boost advertised as robust generalization.
- Evaluate proposal and execution **separately**, including whether initial question answering is intentionally gated by confirmation. Do not call 0/250 first-turn answered an implementation failure unless the product requirement says first-turn answering is expected.
- Independently validate browser harnesses: stability, disabled Run behavior, keyboard navigation, narrow viewport, stale question state and exact backend-call counts.

## Investigation phase E — Decision and deliverables
Produce these as the main answer (and optionally save into appropriately named markdown files if the environment permits):
1. **Executive diagnosis**, ranked root causes, evidence vs inference, exactly why repeated B1–B7t fixes haven't produced acceptable release gates.
2. **Repository call graph and trust boundary map**, with source-path/line references actually inspected.
3. **External research evidence matrix** with precise sources, dated repo implementations, comparable metrics and caveats.
4. **Architecture decision record** comparing ≥3 options with a clear primary recommendation and a fallback if datasets/models are inadequate.
5. **Prioritized 2–4-phase remediation roadmap**, breaking tasks into small, measurable milestones with filenames `task_<phase>.<subtask>_<descriptive_name>.md` (for Group 3, e.g. `task_4.B7u_...`). For each: dependencies, acceptance tests, stop conditions, risk and rollback, not blanket 'GO'.
6. **New evaluation protocol**, test schemas, a human-annotation rubric, adjudication plan, frozen calibration/test policy and realistic budget estimate.
7. **Security review** of confirmation/session/origin/authentication boundaries, with concrete recommendations tailored to local-only vs network-exposed deployment; no unauthorized penetration of third-party systems.
8. **Explicit questions to the user**, only if policy decisions are genuinely unavoidable; show recommended defaults and ramifications rather than blocking research.
9. **Verdict:** replace, repair or simplify the current proposal subsystem; what can safely ship now, what remains blocked, and evidence required before promotion.

## Hard boundaries
- Preserve frozen SEC inputs, production embedding/index and existing model hashes; no rebuild of 10.49M rows.
- No protected TEST access (0/3), no paid generation, OpenRouter, AWS, external writes, installs/downloads or Git commits/pushes without explicit permission.
- Do not edit `.env.example`, unrelated dirty/untracked files, earlier worktree or frozen B7s manifests, test cases, reports, corrections ledger or earlier `Progress.md` entries.
- No optimistic claims of independence when using same lineage/tools to adjudicate tests; recommend a genuine independent audit.
- No live API promotion, scope relaxation, silent unscoped fallback, cross-company filtering, misleading citations, or suggestion-driven execution.
- Distinguish **researching external repositories** (allowed, read-only) from cloning/running untrusted code (not authorized). Respect licenses and avoid introducing dependencies until evaluated.
- Where direct repository access isn't available, provide a file-by-file inspection checklist and mark implementation-specific conclusions provisional.

## Final instruction
**Do not start with a proposed code patch. Start by challenging the underlying problem statement and investigating external solutions.** Prioritize a coherent user-visible product that answers supported financial questions safely over optimizing one synthetic gate. Your recommendation should survive review by someone who did not design the original implementation.
