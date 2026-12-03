# Production store integrity

Full frozen source revalidation completed using read-only source access and DuckDB read_only=True before index startup. The new boundary then denied the production index directory's os.mkdir event from LanceDBConnection initialization. It failed before the filesystem syscall and before table open, row-count validation or vector retrieval. No production write operation reached that denied syscall.

The directory already exists; installed LanceDB 0.37.1 db.py:735 calls Path(uri).mkdir(parents=True, exist_ok=True) unconditionally. Merely permitting arbitrary writes would be inappropriate. A future repair must preserve refusal of actual creation/mutation and test existing protected-directory startup.

No unexplained production mutation was observed, but a completed before/after metadata attestation cannot be claimed: the preflight inventory existed only in process memory when startup failed, and no verified_preflight or inventory artifact was published. Live row count was not reached; the historical 10,487,096 count is not a fresh observation.

All captured existing repository/dataset/freeze/historical report bytes remain unchanged. This is a separate artifact preservation check, not a native-store attestation. No permission changes, rebuild, deletion or DuckDB writes were issued.
