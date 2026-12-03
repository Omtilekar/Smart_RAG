# Dataset completion

| Category | Target | Actual | Eligible | Quarantined |
|---|---:|---:|---:|---:|
| Exact financial facts | 50 | 50 | 0 | 50 |
| Narrative evidence | 50 | 50 | 50 | 0 |
| Time and filing scope | 20 | 20 | 15 | 5 |
| Identity ambiguity | 30 | 30 | 30 | 0 |
| Missing evidence / out-of-window | 25 | 25 | 0 | 25 |
| Unsupported operations | 15 | 15 | 15 | 0 |
| Adversarial | 10 | 10 | 10 | 0 |
| **Total** | **200** | **200** | **120** | **80** |

The numerical target is complete without padding. Completion does not mean every row is eligible: unresolved independent evidence, negative-evidence uncertainty, and known historical template collisions remain explicit.
