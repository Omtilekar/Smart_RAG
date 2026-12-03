# Generation-model comparison methodology

No provider calls are made by this task. Candidate roles are proposals; exact IDs are verified at run time.

## Arms and what was found locally
| Role | Candidate | Verified now | To verify before the run |
|---|---|---|---|
| Local generator | `gpt-oss:20b` (13 GB) or `qwen3.5:9b` (6.6 GB) via `OllamaProvider` | Both are installed (`ollama list`); GPU RTX 5060 Laptop 8 GB VRAM | Ollama version, model digest (judge config records `qwen3.5:9b` digest `6488c96f…`, `gpt-oss:20b` `17052f91…`), context window, tokens/s, VRAM vs CPU offload (20B likely offloads) |
| Cloud generator | A strong model through `OpenRouterProvider` | Endpoint in code only; **no model ID selected, none checked for availability** | Exact model ID, snapshot, context window, price, retention policy, owner approval |
| Judge | A strong model from a *different family* than the generator | Local qwen3.5:9b judge exists; cross-model study vs gpt-oss:20b done on 100 cases, no human validation | Cloud judge ID/approval; a local-only judge fallback |

If cloud use is not approved, the evaluation runs local-only (two local generators, local judge) and states that the cloud comparison is not established.

## Fair-comparison rules
- Same questions, same **frozen retrieved evidence** per question (retrieve once, store the evidence package and its hash, feed every arm).
- Same prompt template, citation format, output schema, instruction text; max output tokens equal; temperature 0 (or lowest supported), seed where supported; thinking/reasoning mode recorded and, where a provider forces a difference, logged as a deviation.
- Prompt/semantic caches off or recorded as part of run identity.
- Retries identical across arms; truncation or context-overflow events recorded per question.
- Per arm record: provider, exact model ID, revision/digest, context window, output cap, temperature/sampling, tool-calling (not used), retention notes, estimated tokens and cost, hardware, role.

## Measurements
Answer correctness (deterministic first for A; human-anchored for B), factual groundedness, claim-level citation support, scope correctness (company/FY/form), abstention behavior, unsupported-claim rate, format compliance (parsable, citation tokens valid), generation latency (p50/p95), cost per question, local tokens/s.

## Analysis
Paired per-question comparison (same item, same evidence), cluster bootstrap by company, report effect sizes with intervals, not only means. "Local approaches cloud" is defined **before running** as: lower bound of the paired difference in claim-supported correctness above a margin the owner sets (e.g., −X points) with unsupported-claim and wrong-scope counts not worse. The margin is pending owner approval and must not be set after seeing results.

Retrieval vs generation attribution: a failure is a *retrieval* failure if the gold evidence was not in the frozen package; a *generation* failure if it was present and the answer is still wrong/unsupported.
