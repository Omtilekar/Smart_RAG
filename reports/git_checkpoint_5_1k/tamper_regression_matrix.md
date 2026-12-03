# Tamper regression matrix

`tests/test_group5_5_1k_candidate.py` (disposable repos). Run together with the 5.1g/5.1i suites: **41 passed**.

| Case | Result |
|---|---|
| Three states + committed object identity; dirty worktree ignored when committed | pass |
| Changed version, parent, removed entry, substituted path, duplicate, source+hash edited together, wrong external digest | rejected |
| `../`, absolute, `C:/` paths, unapproved path even with regenerated digest | rejected |
| Missing source, modified package | rejected |
| Staged: extra path, unapproved deletion, mode change, content change | rejected |
| Committed: wrong parent, unapproved changed file, wrong expected commit | rejected |
| Symlink/junction escape | rejected |

Not covered by a dedicated case: modified reconstruction patch is covered only via the package-hash check.
