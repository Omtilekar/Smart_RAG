# Reconstructing the provisional candidate

Observed: a fresh detached worktree at `8cce38c45f5b70fa015a4a99106b5807a7408470` passed `git apply --check`, applied [candidate_files.patch](candidate-package/candidate_files.patch), and passed the 5.1i verifier with the digest below. The patch supplies nine candidate paths and two 5.1g support paths; the five config files come from the baseline commit. The resulting worktree passed 96 targeted policy/legacy/integrity tests. Git emitted whitespace warnings for existing context within the included historical 5.1f patch; the reconstructed canonical hashes matched.

Current provisional specification SHA-256: `d140f4ef8f4b466f5bf6f9d9ce2a25adeaa86571d2bd1287344518908cbf898b`. Patch SHA-256: `80ff286f941bb865b1b5fd33c84ed9d5c72e24f36c729b22f72d3ed1d2844da6`. The package directory contains the canonical specification, identical manifest, and patch. Verify these hashes from an independently authenticated source before trusting a reconstruction; the digest recorded here is author-generated.

Before executing the reconstructed verifier, independently hash its LF-normalized bytes with trusted tooling and compare them to the verifier entry in the authenticated specification. Its current provisional canonical SHA-256 is `d7f2a1da18e659c6c603ca06785b28b7ad138aa243ebe8c0c543d03b1213386b`. A verifier running from the candidate cannot independently authenticate its own code.

For PowerShell, set `$checkout` to a **new** worktree path and `$package` to this delivered `candidate-package` directory; obtain `$anchor` through the independent review process:

```powershell
git worktree add --detach $checkout 8cce38c45f5b70fa015a4a99106b5807a7408470
git -C $checkout apply --check "$package/candidate_files.patch"
git -C $checkout apply "$package/candidate_files.patch"
New-Item -ItemType Directory -Force "$checkout/reports/candidate_integrity_5_1i/candidate-package" | Out-Null
Copy-Item "$package/candidate_specification.json" "$checkout/reports/candidate_integrity_5_1i/candidate_specification.json"
Copy-Item "$package/candidate_manifest.json" "$checkout/reports/candidate_integrity_5_1i/candidate_manifest.json"
Copy-Item "$package/candidate_files.patch" "$checkout/reports/candidate_integrity_5_1i/candidate-package/candidate_files.patch"
python "$checkout/scripts/verify_group5_5_1i_candidate.py" --root $checkout --expected-digest $anchor
```

Use the repository's Python environment and required dependencies to run the tests in [regression results](regression_results.md). Stop if any command fails. The verifier checks that the worktree HEAD is exactly the parent baseline; after a future candidate commit, review its trusted Git object to obtain the package and anchor, then reconstruct in a detached baseline worktree. The current verifier does not directly verify a worktree whose HEAD has advanced to the future checkpoint.

This repository has `core.autocrlf=true` and no `.gitattributes`; a Windows checkout can convert the specification and patch to CRLF. Their package hashes require the original LF bytes. When obtaining the package from a future trusted Git commit, extract the package files as Git blob bytes (for example, Python `subprocess.check_output(['git', 'show', '<commit>:<path>'])` followed by `Path.write_bytes`) and verify the independently authenticated digest before applying the patch. Do not assume checkout-converted bytes retain the package hashes.
