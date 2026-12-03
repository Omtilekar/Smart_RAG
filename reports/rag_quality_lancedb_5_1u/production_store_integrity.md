# Production-store integrity

The same bounded inventory procedure recorded every existing file under the production LanceDB root plus the XBRL DuckDB file as `(absolute path, size, mtime_ns)`.

The three inventory artifacts are byte-identical:

- Preflight: `111c2ca944eead78056b3fa06a830a3bf8c9bf1d2550c8d819834f0911046d4a`
- Run before model/retrieval startup: `111c2ca944eead78056b3fa06a830a3bf8c9bf1d2550c8d819834f0911046d4a`
- Run after failure/finalization: `111c2ca944eead78056b3fa06a830a3bf8c9bf1d2550c8d819834f0911046d4a`

The production table also passed its frozen contract validation, schema check, scalar-index check, chunk identity probe, and fresh row count of 10,487,096. It was returned pinned to its current version for the local benchmark path. Source/evidence DuckDB reads used `read_only=True`.

No production directory or file creation, modification, deletion, rename, LanceDB mutation, or DuckDB write was observed. The attempt failed during embedding imports before retrieval or contract evaluation.

Limitations:

- This is metadata and contract attestation, not a full content hash of the large vector store.
- Size/mtime inventory may miss adversarial same-size/same-mtime content changes.
- The Python hook does not intercept arbitrary native I/O, although the pinned table and actual benchmark call shape remove mutation methods from the execution path.
- A residual filesystem race exists between path validation and native open.

Within those stated limits, pre/post production-store integrity passed with no unexplained change.
