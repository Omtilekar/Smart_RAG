# Group 3 B7v — Capability matrix and risk register

Date 2026-11-02. Author: Claude Code (same lineage as the candidate and all earlier Group 3 probes): **developer-side, not independent**. **Signed off by: none.** Evidence levels used below: **S** = source/code-backed (I read it), **T** = automated test or scripted run observed in this or an earlier task, **H** = historical report only (not re-measured by B7v), **U** = unverified. Verdicts for the whole package: local engineering closure **CONDITIONAL GO**; independent technical and human product evaluation **NOT ESTABLISHED**; LAN/public/network release **NO GO**.

## 1. Capability matrix
Legend: ✔ supported (evidence level) · ✘ unsupported by design · ? unverified. Modes: **L** = `legacy` (default), **C** = `confirmed_scope_v1` (opt-in), **W** = `workbench_v1` (opt-in, Option A). No mode default was changed.

| Capability | L | C | W | Evidence / note |
|---|---|---|---|---|
| Source-only question answered on the first turn | ✔ (prose is executed by design) | ✘ (`scope_confirmation_required`) | ✘ (same) | S,T: `app.py` confirmed branch; B7u5 L02/L03. Legacy runs prose through routing, retrieval and the provider: **unreviewed exposure**, local-only. |
| Explicit task: one CIK, 10-K, explicit four-digit FY | ✘ | ✔ | ✔ | S,T: `ContractEngine` strict parse; A02–A11. |
| Exact structured fact, FY 2016–2020, enabled tag, accession + unit | ✘ (legacy router can answer facts heuristically) | ✔ | ✔ | S,T: `_structured_fact_outcome`, A21, real-app probe (CIK 1750, FY2019). Exact `(CIK,FY,tag)` lookup; **no structured→dense fallback**. |
| Scoped dense narrative summary, FY 1993–2020, or explicit any-year narrative | ✘ | ✔ | ✔ | S,T. A bounded summary over literal topics; **not** an answer to the original question. |
| User-selected official-name candidate (shared names keep all CIKs) | ✘ | ✘ | ✔ | S,T: `workbench_catalogue.py`; 53 shared normalized names. Candidates are suggestions, never authority. |
| Alias, ticker, brand, subsidiary or historical identity resolution | ✘ | ✘ | ✘ | S: 31 legacy aliases not independently adjudicated and **not promoted**; 27 quarantined seeds never searchable. |
| Execute a CIK known only from the dense inventory | ✘ | ✘ | ✘ (shown as "indexed metadata only … not currently executable") | T: real CIK 20 → `company_unknown`; owner decision pending. |
| Multi-company, multi-year, arithmetic, peer comparison, advice, "latest/current year" substitution | ✘ | ✘ | ✘ | S,T: rejected at preview; no substitution. |
| Preview is side-effect free | n/a | ✔ | ✔ | T: spy-verified (zero dense/XBRL/provider/cache). |
| Run needs a validated task + server-minted, session-bound, single-use plan; replay returns the stored result | ✘ (session only) | ✔ | ✔ | T: A12–A25. |
| Output policy v2: cited substantive text → answered; emoji/punctuation/empty/format-only → `generation_failed`; uncited → `abstained`; `42 [cite]` kept | ✘ (legacy/confirmed keep the older semantics) | ✘ | ✔ | S,T: O01–O17. |
| Citation *mechanical* validity (in-scope chunk ids) | ✔ | ✔ | ✔ | T. **Not** factual entailment. |
| Factual support of a generated answer | ? | ? | ? | U: all runs used a fake provider. |
| Real retrieval relevance / recall | ? | ? | ? | U: scoped spy retriever in tests; real vector search not evaluated here. |
| Dense coverage display: present / absent / **unverified** unless inventory identity + version + live row count match | n/a | n/a | ✔ | T: 13/13 real-index cases (H for the last full run). `present` = indexed chunk(s), **not** a specific filing, fact or answer. |
| XBRL submission presence, XBRL fact presence, exact fact eligibility as three separate things | n/a | n/a | ✔ | S,T. |
| Request boundary: enforced by default, loopback-only, JSON-only, 64 KiB, strict parse, 20 session issues/min, exec 30/min, prepare 120/min, ≤4 in-flight | ✔ | ✔ | ✔ | S (effective values in the BOM), T. |
| UI: New Chat resets scope and plan; executed note is the previewed note; no stale plan after New Chat | n/a | ✔ | ✔ | T: scripted Chrome, developer-authored, desktop 1280 and **measured** 390 px. Not an accessibility or cross-browser certification. |
| Multiple workers, reverse proxy, DNS rebinding, shared principal/tenant, Internet exposure | ? | ? | ? | U: not tested; **release-blocking**. A content digest is not authentication. |
| Exactly-once provider billing across a crash | ? | ? | ? | U: a failed run consumes the plan; a crash can leave `execution_outcome_unknown`. |

## 2. Risk register
Severity: Critical / High / Medium / Low. "Blocks local" means it blocks the *local engineering closure* verdict (none does; several are disclosed conditions). "Blocks network" means it blocks any LAN/public release.

| ID | Risk | Sev | Path / mode | Evidence | Owner needed | Proposed mitigation | Acceptance evidence | Disposition | Blocks local | Blocks network |
|---|---|---|---|---|---|---|---|---|---|---|
| R01 | No independent technical audit | High | all | H,T (developer-only) | independent engineer | Re-run T0–T3 from the frozen manifest using the handoff | Signed reviewer form with their own re-run output | **OPEN** | No (disclosed) | **Yes** |
| R02 | No human task-fidelity evidence | High | W | none | custodian + owner | Authorized 240-request pilot, then a blinded study | Custodian-held results with cluster intervals | **OPEN** | No (no fidelity claim made) | Yes |
| R03 | Real-provider factual support unverified | High | L,C,W dense | U (fake provider) | owner + reviewer | Bounded real-provider smoke on a custodian-held set; human support judgement per claim | Reviewed support rates | **OPEN** | No (no quality claim) | Yes |
| R04 | Real retrieval relevance unverified | Medium | dense | U | owner | Real retrieval evaluation on held-out tasks | Recall/precision report | **OPEN** | No | Yes |
| R05 | Dense-only CIKs nonexecutable; identity authority missing | Medium | W | T (CIK 20) | owner | Authoritative, dated identity source + collision controls (B7u4a note) | Approved identity-source design, then a regression suite | **OPEN – owner decision** | No (documented limitation) | No |
| R06 | 38 B7t proposal-policy tests fail; the logic is **reachable** from C/W `prepare` whenever a note is supplied | Medium | C,W (advisory flags, note-stage advice/override wording) | T (38 stable IDs) | owner | Keep as unresolved; any prefill/parser/Q&A feature must carry them or a reviewed replacement; owner decides archival | All 38 fixed, or a prospectively reviewed replacement contract | **OPEN – carried honestly** | No (execution authority unaffected: the note never executes) | Yes (untriaged advisory behaviour) |
| R07 | Legacy default executes prose; operator may assume the safer mode | High | L | S,T | owner | Operator runbook: use `--query-contract workbench_v1`; consider changing the default only under separate authorization | Runbook + owner decision on defaults | **OPEN – disclosed** | No (local only) | **Yes** |
| R08 | Network threat model absent (multi-worker session/plan stores, proxy headers, DNS rebinding, shared principal) | Critical | all | U | security reviewer | Authenticated ingress, tenancy, network review, quotas | Independent security review | **OPEN** | n/a | **Yes** |
| R09 | In-memory sessions/plans; crash can leave outcome unknown; exactly-once billing not guaranteed | Medium | C,W | T (A24/A25), S | engineering | Durable idempotency keys if ever networked | Crash-injection test with provider-side idempotency | **OPEN** | No | Yes |
| R10 | Alias adjudication: 31 not independently reviewed, 27 quarantined seeds, 53 shared names | Medium | W | S,T | custodian | Independent adjudication with dated official sources | ≥ 2 independent reviewers per promoted alias | **OPEN** (nothing promoted) | No | No |
| R11 | Candidate is uncommitted/untracked; HEAD does not reproduce it | High | process | S | owner | BOM + B7u1a checkpoint now; a path-specific commit plan for a later authorized commit | Owner-authorized commit/tag matching the BOM digest | **OPEN – plan only** | **Disclosed condition** | Yes |
| R12 | Known harness revisions (B7u5 T1 run 1 and revision 2 failed; earlier B7u3a/B7u4 oracle fixes) | Low | tests | T (ledgers kept) | reviewer | Reviewer re-derives results from the raw run-1 files and the ledger | Reviewer concurs or objects in writing | **OPEN** | No | No |
| R13 | 20 session issues/min can 429 a rapid legitimate reload | Low | C,W | T (T21) | owner | Document for operators | Runbook line | **OPEN – owner decision** | No | No |
| R14 | `request_boundary="off"` is a trusted in-process bypass (tests only) | Medium | all | S,T (refused for real dependencies / local entrypoint) | engineering | Keep refused on real-dependency path; never expose a callable switch | E01/E03 stay green | **MITIGATED, residual disclosed** | No | Yes |
| R15 | Coverage metadata misread as filing existence | Medium | W | S,T (UI copy) | UX reviewer | Keep the "does not show a filing exists" wording | Review of copy in context | **MITIGATED, review pending** | No | No |
| R16 | Browser evidence is one Chromium (headless 156), Windows, scripted | Low | UI | T | reviewer | Cross-browser and assistive-technology review | Report | **OPEN** | No | Yes |
| R17 | `.env.example` and `Progress.md` modified before this work; secrets-adjacent file | Low | process | S | owner | Leave untouched; exclude from any commit plan | Owner decision | **OPEN – out of scope** | No | No |

No risk above is "closed" on the basis that a developer report saw no exploit.
