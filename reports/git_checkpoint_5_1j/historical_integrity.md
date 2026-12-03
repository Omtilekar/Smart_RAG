# Historical integrity

The four B7u5/B7v/5.1a evidence files and the earlier 5.1g candidate manifest have the same exact SHA-256 values as the 5.1i preflight. Live historical verification reported B7u5 PASS and B7v PASS. No historical manifest was rewritten. The exact hashes are in [final_safety_observed.json](final_safety_observed.json).

Primary HEAD remains `8cce38c45f5b70fa015a4a99106b5807a7408470` and the primary index SHA-256 is unchanged with zero staged paths. No pre-existing status record disappeared; no historical prompt deletion was staged. Runtime indexes and databases were not rehashed or opened.
