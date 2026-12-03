# Checkpoint preflight ? blocked

Starting branch `main`, HEAD `8cce38c45f5b70fa015a4a99106b5807a7408470`; expected parent matches. Primary index contained 0 staged paths. Preflight recorded 16 modified, 111 deleted and 132 untracked paths. The 111 historical deletions are excluded. Full status, index identity, file hashes and path safety checks are recorded in [preflight_observed.json](preflight_observed.json).

The boundary report yielded 16 distinct paths: nine candidate files, two 5.1g support files, and five package/specification files. The set matched the specification; all paths existed within the repository, and their declared hashes, canonical serialization, duplicate spec/manifest copies and patch digest matched. The independent specification SHA-256 calculation was `d140f4ef8f4b466f5bf6f9d9ce2a25adeaa86571d2bd1287344518908cbf898b`; patch SHA-256 `80ff286f941bb865b1b5fd33c84ed9d5c72e24f36c729b22f72d3ed1d2844da6`. These locally generated hashes are not independent authentication. Runtime data, indexes, `.env`, caches, deleted prompts and unrelated changes are excluded. `core.autocrlf=true`.

Before staging the primary index, an isolated worktree reproduced a mandatory verification failure. No primary staging or commit was attempted. See [fresh worktree verification](fresh_worktree_verification.md).
