# Local DEV receipt state machine

CREATED -> RUNNING -> COMPLETED | FAILED | INTERRUPTED. CREATED may also transition to FAILED or INTERRUPTED. Terminal states have no outgoing transitions.

Each state is an immutable numbered JSON event, linked by the previous event's canonical SHA-256. A new event is written to a unique temporary file, flushed with fsync, then atomically published using a no-replace NTFS hard link. Existing receipts/events are never replaced. Local NTFS publication was exercised successfully in tests. This is cooperative local integrity, not independently authenticated authorization or a malicious-process sandbox. Power-loss persistence ultimately depends on filesystem/storage guarantees; fsync is used for file contents, and no stronger hardware guarantee is claimed.

The ledger holds an exclusive Windows byte-range lock for the whole run. Another process cannot create or operate a run while it is held. The OS releases the lock on a process crash, while CREATED/RUNNING events remain. A new run is refused until an explicitly authorized interruption-recovery operation appends INTERRUPTED; it never restarts the old run. A terminal authorization ID cannot be used again.

A crash before the first event is published can leave an empty reserved UUID directory. It fails closed and requires manual investigation; it is not silently deleted or reused. This edge case is not automatic recovery. Event files are cooperative local controls and can be defeated by an operator who edits the ledger directly.

No real recovery operation was needed or performed. The legacy 5.1s receipt remains consumed and immutable; it is pinned by SHA-256 in the new CLI.
