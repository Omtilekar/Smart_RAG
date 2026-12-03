# Dataset change ledger

The machine-readable ledger is `eval_datasets/rag_quality_5_1p/dataset_change_ledger.json`.

| Action | Count | Description |
|---|---:|---|
| Retained | 150 | Original ID, question text, expected behavior, and source identity retained; automation metadata added |
| Corrected evidence binding | 12 | Existing narratives gained verified stable chunk IDs, exact source hashes, and explicit silver reference claims |
| Added | 38 | New real-10-K narrative passages selected by deterministic employee-count pattern |
| Replaced | 0 | No original question was replaced |
| Quarantined | 80 | Overlaps the retained population; reasons remain on each row |

All 162 original IDs and question texts compare equal to 5.1o. The successor changes `dataset_version`, adds lineage in `notes`, and adds evidence-tier, uncertainty, verification, evidence-hash, contamination, and eligibility metadata.
