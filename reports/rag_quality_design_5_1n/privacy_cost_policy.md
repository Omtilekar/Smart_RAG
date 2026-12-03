# Privacy, cost and provider-use policy (to be approved before any cloud call)

## Data classification
| Data | Class | Note |
|---|---|---|
| SEC filing text, XBRL facts | public | Retrieved evidence from public EDGAR |
| Question text, system prompt, reference answers, rubric | **internal/unreleased** | Not public even if built on public sources |
| Run logs, telemetry, session/plan tokens, local paths, `.env` | **sensitive/non-public** | Must never be sent |
| Protected TEST content | **restricted** | Never leaves the machine, never sent to any provider |
| Gold labels and human-review records | internal | Not sent to generators; judge sees only what its rubric needs |

"Public filing" does not make the whole request safe: prompts and metadata can leak unreleased evaluation design, reference answers, or local details. Only the question, the fixed evidence package, and the fixed instruction template go to a generator; nothing else.

## Controls
- Cloud use is **off by default**. Local-only mode (local generator + local judge) must be fully usable.
- API keys only from the environment, never in prompts, logs, reports, or run records (`run_logging._check_no_secrets` exists for run records; extend scrub to request/response logs).
- Log request/response hashes and token counts; store response text locally; never log headers/keys.
- Redaction: strip local paths, hostnames, user names, session tokens before any outbound payload; a pre-send checker rejects payloads containing those patterns or any reference answer.
- Retention: record the provider's retention/training policy for the chosen model and route (OpenRouter forwards to underlying providers: policy varies by model); prefer providers with zero-retention/no-training options; owner confirms.
- Reference answers and gold labels are never sent to the generator; send to a judge only when its rubric requires and the owner approves.

## Budget (proposals; owner must set numbers)
| Control | Proposal |
|---|---|
| Max total evaluation spend | owner-set cap; pilot estimate must be produced first from measured token counts (offline: evidence package tokens × arms × 200) |
| Max per-run spend | ≤ 25% of total |
| Max concurrent requests | 2 (matches the 2-concurrent browser/run limits used elsewhere; OpenRouter rate limits apply) |
| Retries | ≤ 2 with exponential backoff, only on 429/5xx; every retry counted in cost |
| Token budget | max output tokens fixed and identical across arms; evidence length cap fixed |
| Rate-limit handling | honor `Retry-After`; pause, do not parallelize around limits |
| Cancellation | hard kill switch: spend/timeout/anomaly triggers stop and writes partial results flagged `incomplete`; no automatic resume without owner say-so |
| Pre-run | dry run of the payload builder with a fake provider; estimate cost from tokenizer counts; show the owner the estimate |

No API keys were requested or exposed in this task, and none appear in these reports.
