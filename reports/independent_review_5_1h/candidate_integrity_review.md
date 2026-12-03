# Candidate integrity review

The manifest names `group5_5_1g_candidate_v1`, parent/head `8cce38c45f5b70fa015a4a99106b5807a7408470`, and seven sorted paths. All seven current canonical-LF SHA-256 values independently matched the manifest. It records five config identities, four historical evidence identities, the 5.1f patch, dense index identity/row-count references, `data/xbrl.duckdb`, and excluded dirty/runtime files. The declared boundary contains no secrets or large binary. The live manifest hash is `a59bfca03769d8453b274bc9e4baa64445283207de683735a1770ce518b66602`; that hash is recorded in this review, but the verifier does not enforce it.

The seven content paths are `scripts/verify_group5_5_1g_candidate.py`, `src/api/query_contract.py`, `src/guards/input.py`, `tests/test_b7t_proposal_policy.py`, `tests/test_b7u5_technical_audit.py`, `tests/test_b7v_handoff.py`, and `tests/test_group5_5_1g_candidate.py`. Five are tracked modifications and two are untracked. They are sorted in the manifest, but the verifier does not enforce ordering or membership. The only patch artifact covers the three 5.1f files; it does not supply the four 5.1g verification paths.

The verifier's historical B7u5/B7v routines do check the fixed 5.1a commit and preserve explicit unavailable-evidence errors. The current routine checks a fixed candidate ID and fixed parent string, then iterates whatever paths/hashes the mutable manifest supplies. It does not check actual Git HEAD or ancestry, fixed expected path set/count, path containment, manifest digest, raw hashes, duplicate/extra rows, or metadata assertions. `tests/test_group5_5_1g_candidate.py` has two cases: baseline pass and changed-source-byte rejection; the material missing cases were not covered.

## Controlled temporary-copy probes

All probes used a separate temporary directory containing only declared files, config/evidence references, patch, and copied manifest. The real candidate and frozen artifacts were not mutated. Full machine-readable observations are in [tamper_observed.json](tamper_observed.json).

| Mutation | Observed | Required interpretation |
|---|---|---|
| Source byte altered; source missing; wrong candidate ID; wrong parent SHA; nonexistent relative path | Rejected | Basic checks work. |
| Status changed to `APPROVED`; `head` changed to zero SHA | Accepted | Metadata and Git ancestry are not validated. |
| Candidate row removed; path substituted with another declared path/hash; duplicate extra row | Accepted | Seven-file boundary is not enforced. |
| Source altered and corresponding canonical hash edited | Accepted | Manifest has no trusted anchor; candidate bytes are freely redefinable. |
| Naive LF-to-CRLF replacement on a mixed-EOL source | Rejected | Probe introduced extra CR bytes; this is not a pure EOL conversion. |
| First normalize to LF, then convert all LF to CRLF | Accepted | Intended canonical-LF equivalence works, but exact raw byte identity is not enforced. |

**Blocking finding:** `current_candidate()` returning no errors only proves that the files named by the supplied manifest match hashes in that same supplied manifest. It does not prove that this is the reviewed seven-file candidate. The `current 5.1g: PASS` CLI line must not be used as a release authorization. Fix with an external immutable manifest identity or reviewed Git object, fixed path allowlist/count, actual ancestry check, safe relative-path checks, and negative tests for each mutation. The corrected candidate should be repackaged for clean-checkout reconstruction.
