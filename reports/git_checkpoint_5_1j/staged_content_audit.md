# Isolated staged-content simulation

**No files were staged in the primary repository.** A separate worktree based on `8cce38c45f5b70fa015a4a99106b5807a7408470` applied the approved patch and staged exactly the 16 paths from the boundary report solely to test the proposed operation. All 16 staged blobs matched the expected normalized SHA-256 or exact canonical package identity; all modes were `100644`. The Git blob IDs are from that isolated index, not a commit. `core.autocrlf=true`; normalized hashes were used only for manifest rows that permit LF normalization.

| Path | Mode | Git blob | LF-normalized SHA-256 | Match |
|---|---|---|---|---|
| `scripts/verify_group5_5_1g_candidate.py` | `100644` | `271de17680251150e83a19bc23d2ceb7f47b3c01` | `5c3e331c2fcfa53947aad7b31ea1478e0ccbbc14ed349c410a943694d73c603f` | PASS |
| `scripts/verify_group5_5_1i_candidate.py` | `100644` | `07117f662b03975f9c7342228257bff7e82cc91e` | `d7f2a1da18e659c6c603ca06785b28b7ad138aa243ebe8c0c543d03b1213386b` | PASS |
| `src/api/query_contract.py` | `100644` | `fefcf302640cdebda4183bea0d5a71ad470ba1bc` | `fde1748b5bac3494f29a96f8d63bef3b78f782f484a26ccd7dc646ffe800e8d3` | PASS |
| `src/guards/input.py` | `100644` | `b0e3039e66ea5d90f0fd329eef1615b24064d446` | `a5383e3e608459c1144de2eeb487351c4d7060f8227663a20758afc88c0ed5de` | PASS |
| `tests/test_b7t_proposal_policy.py` | `100644` | `0c0acb5126326fde42338062fddf984b6e2d4e40` | `13e0d5cf37c38deeda1d6b6ccc9d177ddb7654e74004bb33dcef9d803549fb72` | PASS |
| `tests/test_b7u5_technical_audit.py` | `100644` | `6704a1c7dc24321bdad3e0ec42837317df6bd862` | `b2072a97f99ecd2315e69e96e9c8a0890c2d7d5ebc1636685c9f6a04ade4e289` | PASS |
| `tests/test_b7v_handoff.py` | `100644` | `66557e1ea83d735a9d3493cbd5eb0e27785e0db5` | `df3ca529b923b8cde763ad72afdd65d048a7d0c2da23e90dbe259b83658bb41d` | PASS |
| `tests/test_group5_5_1g_candidate.py` | `100644` | `447b028489919e432c0b9e93eb380dc02bc169df` | `95a23d85b4a97dd97167ca42e0bc3e8b1c7f9a38638bce9368916664dc0c0ecd` | PASS |
| `tests/test_group5_5_1i_candidate.py` | `100644` | `f6b988380a0617fe9145fb97521184cab603f828` | `2b50986984e4397cc0bb7831a6000488ca420cc567b8ac4c88eeed2e53300125` | PASS |
| `reports/versioned_candidate/5_1f_repair.patch` | `100644` | `37426a2331234639889580106714c5fc977a2ab5` | `17c7aca50aa82ab560ba1ecdc030f2113853d7f58b7965125063e02bac8e1443` | PASS |
| `reports/versioned_candidate/group5_5_1g_candidate_v1.json` | `100644` | `8795e7986bdac5079c35c9c16ab1905f394b654b` | `c169194d8931732bcffe5ddfb04e51e453031b18c7d2de7085914cdeed7a8225` | PASS |
| `reports/candidate_integrity_5_1i/candidate_specification.json` | `100644` | `f96cf65a57ec357bcf22778b7ebf3972cb3c85ad` | `d140f4ef8f4b466f5bf6f9d9ce2a25adeaa86571d2bd1287344518908cbf898b` | PASS |
| `reports/candidate_integrity_5_1i/candidate_manifest.json` | `100644` | `f96cf65a57ec357bcf22778b7ebf3972cb3c85ad` | `d140f4ef8f4b466f5bf6f9d9ce2a25adeaa86571d2bd1287344518908cbf898b` | PASS |
| `reports/candidate_integrity_5_1i/candidate-package/candidate_files.patch` | `100644` | `09fc65cd3273e9914fec39ed64eec646e1019120` | `80ff286f941bb865b1b5fd33c84ed9d5c72e24f36c729b22f72d3ed1d2844da6` | PASS |
| `reports/candidate_integrity_5_1i/candidate-package/candidate_specification.json` | `100644` | `f96cf65a57ec357bcf22778b7ebf3972cb3c85ad` | `d140f4ef8f4b466f5bf6f9d9ce2a25adeaa86571d2bd1287344518908cbf898b` | PASS |
| `reports/candidate_integrity_5_1i/candidate-package/candidate_manifest.json` | `100644` | `f96cf65a57ec357bcf22778b7ebf3972cb3c85ad` | `d140f4ef8f4b466f5bf6f9d9ce2a25adeaa86571d2bd1287344518908cbf898b` | PASS |

A bounded high-confidence pattern scan of these 16 blobs found 0 matches for AWS access-key prefixes, private-key headers, GitHub/OpenAI token forms and long literal bearer tokens. No dedicated secret scanner was available; this is not proof that every possible credential was excluded. The simulation's `git diff --cached --check` returned **2**, reporting trailing whitespace/blank-line diagnostics in the two included patch artifacts. The 5.1i reconstruction report already disclosed whitespace warnings in the embedded historical patch; no candidate bytes were changed to suppress them. Full redacted diagnostics and hashes are in [staged_simulation_audit.json](staged_simulation_audit.json).

The verifier passed before simulated staging but returned exit 1 afterward, rejecting six approved paths because their index tracking state changed. Consequently the requested staged-content gate did not pass, and the primary index remains untouched.
