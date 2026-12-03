# Staged content audit / whitespace diagnosis

Nothing was staged in the primary index. In the isolated clone, `git diff --cached --check` reports 40 diagnostics:

- 32 in `candidate-package/candidate_files.patch`; 8 in `reports/versioned_candidate/5_1f_repair.patch`.
- No CRLF present. All are intended literal content: a blank context line in a unified diff is a lone space, and the payload embeds other patches (`++ ` lines are `+ ` lines of nested patches).
- They are not genuine defects. "Fixing" them would alter frozen bytes (`5_1f_repair.patch` is a legacy support file whose hash is pinned), change the payload encoding, or add a whitespace attribute (a new path). `--check` must not be weakened, so this needs an owner decision.
- Options: (a) regenerate the payload as `git diff --binary` with a temporary `-diff` attribute (base85, whitespace-free) and exempt `5_1f_repair.patch` through a reviewed `.gitattributes` (new path); (b) owner accepts documented literal-whitespace exceptions for those two files.
