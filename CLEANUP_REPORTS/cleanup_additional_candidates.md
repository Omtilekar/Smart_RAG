# Additional cleanup opportunities — no deletion authorized

The following were reviewed after cache removal and left untouched. Sizes are logical pre-cleanup measurements unless stated otherwise; they are not additive to bytecode savings where roots overlap.

| Path | Purpose and evidence | Potential space | Classification | Dependency / recovery risk |
|---|---|---:|---|---|
| `.tmp/duckdb_temp_storage_*.tmp` (exact paths in the audit inventory) | DuckDB spill files; no running `duckdb.exe` found, but unrelated Python processes exist and open handles were not proven absent | About 2.57 GiB | MANUAL REVIEW | An active SQL query can fail if its spill is removed. Confirm process ownership and a clean shutdown first. |
| `.tmp/archify-tools/` | Local third-party Archify checkout/archive, 1,209 files; 41 exact-copy groups inside | 145,205,576 bytes | MANUAL REVIEW | Could be needed for architecture rendering or a pinned local tool. Preserve version/source and unique reports before removal; re-download may require network. |
| `.venv/` | Local Python environment, about 3.98 GiB before bytecode cleanup | About 3.64 GiB remains | KEEP for current development / MANUAL REVIEW for later rebuild | Requirements files exist, but a fully pinned offline rebuild was not demonstrated. Do not remove for this task. |
| `infra/terraform/.terraform/providers/registry.terraform.io/hashicorp/aws/6.64.0/windows_amd64/terraform-provider-aws_v6.64.0_x5.exe` | Downloaded Terraform provider binary | 869,559,944 bytes | MANUAL REVIEW | `.terraform.lock.hcl` is ignored and must be preserved. Reinstall likely requires network or a provider mirror. No Terraform operation was run. |
| `.archify/` | 32 untracked architecture deliverables and visual checks | About 3.4 MiB | MANUAL REVIEW | May be unique evidence; owner must identify authoritative render before archiving. |
| `project_plan/architecture*.d2/.png/.svg` | Untracked diagram sources and renders | About 6 MiB | MANUAL REVIEW | Some files may feed published docs; trace references and select an authoritative version first. |
| Root `*.log`, `results/*.log`, `results/*.jsonl` | Acquisition and Group 3 evidence | Small | KEEP — HISTORICAL | The 13 excluded 5.1a evidence files are hash-bound to the checkpoint and all remain present. Do not group-delete logs. |
| Intermediate `artifacts/` and `results/` | Frozen benchmarks, normalized corpora, embeddings, indexes, scorecards | Over 132 GiB under `artifacts/` | KEEP pending lineage review | Expensive rebuild, protected TEST restrictions, and checkpoint reproducibility. No deletion proposed. |

No additional candidate was removed. Further space estimates require a separate process/provenance review and explicit approval. Temporary-file age or Git-ignore status alone is insufficient evidence.
