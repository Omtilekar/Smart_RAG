# Tamper resistance

The **19 passing** integrity tests use isolated temporary Git repositories and an expected digest supplied independently of the mutable fixture specification. A Windows junction to an outside directory exercised the escape check. No real checkpoint was mutated. Tests of changed specifications retain the original expected digest unless indicated; a digest selected by the attacker is not a trusted anchor.

| Probe | Observed |
|---|---|
| Matching content; normalize LF to CRLF | Pass, as permitted by declared LF normalization |
| Missing source; modified source | Rejected |
| Wrong candidate version; wrong parent; wrong recorded head; changed status; extra specification field | Rejected |
| Deleted entry; substituted path; duplicate or extra row | Rejected |
| Changed source and changed specification/manifest hash together | Rejected against original digest |
| Absolute path, traversal, Windows drive path, unexpected path | Rejected even with a recomputed fixture digest |
| Duplicate path | Rejected even with a recomputed fixture digest |
| Manifest differs from canonical specification | Rejected |
| Missing expected digest | Rejected |
| Actual Git HEAD changed | Rejected |
| Reconstruction patch changed | Rejected |
| Junction escape | Rejected |

All six original 5.1h cases were reproduced as accepted before repair and are rejected by the anchored 5.1i checks. Because the currently recorded expected digest is self-generated and local, these are **provisional integrity results** until that digest or a Git object is independently authenticated. The legacy 5.1g verifier was also made to fail closed rather than approve an unanchored identity.
