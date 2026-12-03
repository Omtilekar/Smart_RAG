# Dataset lineage and contamination

## Pools and lineage
| Pool | Source | Contamination status |
|---|---|---|
| A historical regression (20) | 20 numeric rows sampled from `results/phase_2_4_dev.json` (December year-end, FY 2016–2020, filing in index) | `NOT_APPLICABLE`. These rows were tuned on, so they are never held-out |
| B candidate held-out (162) | SEC XBRL facts, index chunk text, `submissions`, and the product contract | 162 × `UNKNOWN`. Never claimed clean |
| C synthetic (5) | Hand-made fixtures | `NOT_APPLICABLE` |

Pool B text appears nowhere in Pools A or C. The validator rejects identical normalized text across pools, and a test checks the generated files.

## Material permitted and checked
| Source | Used for |
|---|---|
| `results/phase_2_4_dev.json` (1,932 questions) | text, CIK and (CIK, FY, tag) comparison |
| `results/phase_2_4_ci_golden.json` (200) | text and CIK |
| 20 Group 3 tuning manifests (`configs/group3_b7*manifest*.json`, `group3_b7t_*.json`): 5,233 question strings and their CIKs | text and CIK comparison |
| `results/phase_2_4_split_manifest.json` (IDs and component CIKs only) | CIK exclusion of every DEV and TEST component. 2,379 component CIKs |

Together these gave 7,365 historical texts and 7,351 excluded CIKs. A Pool B row uses a company from none of them.

The Group 3 harvest first included entity-catalogue and alias configs, which excluded nearly every company. I restricted it to question manifests. This is conservative about tuning data and does not weaken the TEST exclusion, which comes from the split manifest.

## Checks run (all 162 Pool B rows)
| Check | Findings |
|---|---|
| Exact duplicate text | 0 |
| Normalized duplicate text | 0 after removing 5 colliding D rows and replacing them |
| Near-duplicate template | 0 (shingle Jaccard ≥ 0.8 after masking entity names and numbers) |
| Repeated (CIK, FY, tag) | 0 |
| CIK overlap with tuning material | 0 |
| Answer leakage (value digits inside the question) | 0 |

The 5 collisions were real: Group 3 had already asked "What was <Name>'s total assets for fiscal year 2018?" for Cigna, US Ecology, Energy Transfer Partners, Yuma Energy and BBX Capital. The builder now skips any D candidate whose normalized text is already in historical material.

## Not checked, so `UNKNOWN`
- **Protected TEST text** was not opened, so text overlap with it cannot be tested. The CIK exclusion removes the main risk, since TEST components share CIK-based groups with DEV. Textual overlap remains unestablished.
- **Phase 2 pre-split dataset** (`phase_2_3_evaluation_dataset.json`) was not read, because it contains TEST questions.
- **FinanceBench** and other benchmark overlap was not checked. Pool B has no FinanceBench-derived rows.
- **Model pretraining exposure:** SEC filings are public, so memorization cannot be excluded.

## Pool A in this task
The runner accepts Pool A in `mechanics` mode, and the 3-query smoke test used it. Those results prove mechanics only and are not a quality claim.
