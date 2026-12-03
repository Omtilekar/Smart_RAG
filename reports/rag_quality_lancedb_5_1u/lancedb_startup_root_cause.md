# LanceDB startup root cause

Reproduction used Python 3.11.9, Windows 10.0.26300, and LanceDB 0.37.1 against the configured production root:

`C:\Om\Codes\RAG\artifacts\indexes_full\754d9c898772c332\ba99e2f7861c48bc\qwen3-embedding-0.6b_97b0c614`

The target existed, was a directory, was not a symlink, and every component from `C:\Om` through the leaf had Windows directory attributes `16` with no reparse-point bit.

Observed call:

- API: `Path.mkdir`
- Mode: `0o777`
- `parents=True`
- `exist_ok=True`
- Call chain: `open_database` → `lancedb.connect` → `LanceDBConnection.__init__` (`db.py:735`) → `Path.mkdir` → `os.mkdir` → `local_runtime_boundary.audit`
- Rejection: `BenchmarkError: production-data write forbidden`

On the stable existing real directory, Python's normal call would catch the existing-directory condition and return successfully because `exist_ok=True`. The audit hook rejected the lower-level operation before that handling occurred.

The repair validates the target twice: when entering the scoped context and again from the intercepted LanceDB call. It checks absolute/canonical identity with `samefile`, rejects UNC and extended paths for this approved local root, rejects missing or non-directory targets, walks every component with `lstat`, and rejects symbolic links and Windows reparse points. It then returns without calling `os.mkdir`, so the approved operation causes no observable filesystem mutation.

No generic directory-creation permission was added. Missing paths, new child paths, relative paths, similarly prefixed paths, files, links/reparse points, and calls outside the verified LanceDB/local-startup stack remain refused.
