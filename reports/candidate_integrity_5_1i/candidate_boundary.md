# Candidate boundary and proposed staging scope

Candidate `group5_5_1i_candidate_v1` extends the original seven 5.1g paths with a 5.1i verifier and its tests: **nine candidate files**. The baseline is commit `8cce38c45f5b70fa015a4a99106b5807a7408470`. The [specification](candidate_specification.json) records the original seven paths, nine LF-normalized SHA-256 values, modes, tracked state, five configuration hashes, runtime references, two legacy support files, and the reconstruction-patch hash. It is provisional and is not a new Git commit.

The following is the **exact proposed staging list** for a later authorized checkpoint. No listed path has unrelated dirty changes; five candidate paths contain the already-reviewed 5.1f/5.1g work, and the two 5.1g support files are pre-existing untracked evidence. All nine candidate files and both support files are in the reconstruction patch. The remaining five files are delivered with it. All 16 paths are required by the stated reconstruction/verification workflow.

| Path | State | Why included |
|---|---|---|
| `scripts/verify_group5_5_1g_candidate.py` | New, pre-existing | Preserves historical checks and disables unanchored legacy approval. |
| `scripts/verify_group5_5_1i_candidate.py` | New | Digest, path, content, Git and package verifier. |
| `src/api/query_contract.py` | Modified, pre-existing candidate | 5.1f repair plus ZAP reporting-subject correction. |
| `src/guards/input.py` | Modified, pre-existing candidate | 5.1f guard repair. |
| `tests/test_b7t_proposal_policy.py` | Modified, pre-existing candidate | Proposal and ZAP cases. |
| `tests/test_b7u5_technical_audit.py` | Modified, pre-existing candidate | Historical checkpoint tests. |
| `tests/test_b7v_handoff.py` | Modified, pre-existing candidate | Historical B7v tests. |
| `tests/test_group5_5_1g_candidate.py` | New, pre-existing candidate | Legacy identity retirement and preserved manifest. |
| `tests/test_group5_5_1i_candidate.py` | New | Tamper and canonical identity tests. |
| `reports/versioned_candidate/5_1f_repair.patch` | New, pre-existing support | Required by the legacy drift check. |
| `reports/versioned_candidate/group5_5_1g_candidate_v1.json` | New, pre-existing support | Preserves prior candidate identity and is used by legacy checks. |
| `reports/candidate_integrity_5_1i/candidate_specification.json` | New | Canonical provisional specification. |
| `reports/candidate_integrity_5_1i/candidate_manifest.json` | New | Canonical manifest, byte-identical to the specification. |
| `reports/candidate_integrity_5_1i/candidate-package/candidate_files.patch` | New | Complete 11-file reconstruction payload. |
| `reports/candidate_integrity_5_1i/candidate-package/candidate_specification.json` | New | Specification included in the portable package. |
| `reports/candidate_integrity_5_1i/candidate-package/candidate_manifest.json` | New | Manifest included in the portable package. |

The five config paths are tracked at the baseline and verified, not modified. Deleted historical prompts, unrelated dirty application/UI/cache work, secrets, `.env`, datasets, vector indexes, databases, caches, environments and architecture outputs are excluded. Review reports and preflight inventories are useful handoff artifacts but are outside this proposed 16-path source/verification staging scope. If they are to be checkpointed, review them separately.

Only after a separate checkpoint authorization, the following PowerShell commands stage exactly that proposal for inspection. Inspect the resulting index before creating a commit:

```powershell
$paths = @(
  'scripts/verify_group5_5_1g_candidate.py',
  'scripts/verify_group5_5_1i_candidate.py',
  'src/api/query_contract.py',
  'src/guards/input.py',
  'tests/test_b7t_proposal_policy.py',
  'tests/test_b7u5_technical_audit.py',
  'tests/test_b7v_handoff.py',
  'tests/test_group5_5_1g_candidate.py',
  'tests/test_group5_5_1i_candidate.py',
  'reports/versioned_candidate/5_1f_repair.patch',
  'reports/versioned_candidate/group5_5_1g_candidate_v1.json',
  'reports/candidate_integrity_5_1i/candidate_specification.json',
  'reports/candidate_integrity_5_1i/candidate_manifest.json',
  'reports/candidate_integrity_5_1i/candidate-package/candidate_files.patch',
  'reports/candidate_integrity_5_1i/candidate-package/candidate_specification.json',
  'reports/candidate_integrity_5_1i/candidate-package/candidate_manifest.json'
)
git add -- $paths
git diff --cached --name-only
git diff --cached --stat
```

After a reviewer confirms the staged contents and the owner authorizes the checkpoint, a possible commit command is `git commit -m "Checkpoint 5.1i candidate integrity"`. These are proposed commands only; none was run in this task.
