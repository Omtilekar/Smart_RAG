# Candidate version and scope

- Previous: `group5_5_1i_candidate_v1` (16 paths, unchanged on disk). New (provisional): `group5_5_1k_candidate_v1`, parent `8cce38c45f5b70fa015a4a99106b5807a7408470`.
- Why a new version: the verifier code changed, which changes candidate bytes; 5.1i evidence must stay immutable.
- Required scope is **18 paths**: the 16 authorized in `candidate_boundary.md` plus `scripts/verify_group5_5_1k_candidate.py` and `tests/test_group5_5_1k_candidate.py`. These two are **outside the 16-path authorization**.
- Could the fix fit in 16? Only by editing the 5.1i spec/manifest/package files in place, which violates the immutability requirement. So owner authorization for the 2 extra paths is needed.
- Spec: `candidate_specification.json` here; package `candidate-package/candidate_files.patch` (sha256 3ce9a7f6...). The digest is provisional until independently approved.
- Excluded: deleted prompts, other dirty app/UI work, reports, `.env`, data/indexes/databases.
