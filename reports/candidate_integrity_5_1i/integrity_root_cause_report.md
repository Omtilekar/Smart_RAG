# Integrity root causes and repairs

Before editing, all six 5.1h mutations were repeated in temporary copies against the original `group5_5_1g_candidate_v1` manifest (SHA-256 `a59bfca03769d8453b274bc9e4baa64445283207de683735a1770ce518b66602`). Each was accepted; [pre_repair_mutations.json](pre_repair_mutations.json) records the observations. None used the real candidate as a mutation target.

| Mutation | Original cause | 5.1i repair |
|---|---|---|
| Changed status to APPROVED | No manifest identity anchor | Require caller-supplied specification digest and exact canonical manifest/specification bytes. |
| Changed `head` | Metadata ignored | Check recorded head and parent against fixed baseline, and check actual Git HEAD. |
| Removed candidate row | Iterated only declared paths | Require exact ordered nine-path set. |
| Replaced a row with another file/path/hash | No fixed allowlist or duplicate check | Require fixed path set, uniqueness and safe paths. |
| Added duplicate candidate row | No count or uniqueness constraint | Reject extra and duplicate entries. |
| Changed source and its manifest hash | Manifest authenticated itself | Compare specification to independently supplied digest before accepting content. |

The 5.1i verifier also checks the reconstruction patch, five configuration files, two legacy support files, file types, declared line-ending policy, Git tracking and modes, and path safety. It rejects symlink/junction escapes. Legacy `current_candidate()` in the 5.1g verifier now always reports its identity as unanchored, while preserving historical B7u5/B7v checks. It cannot produce a successful current 5.1g verdict.

The digest recorded in this package was generated in the same workflow as the candidate. It detects subsequent changes when supplied unchanged, but is **not an independent authenticity anchor**. A reviewer must acquire an independently authenticated digest or a reviewed Git object before relying on the result.
