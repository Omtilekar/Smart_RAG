"""Group 3 Task 4.B7u2a - bounded, read-only (cik, fiscal_year) inventory of the frozen dense index.

Projects ONLY `cik` and `fiscal_year` (plus the Lance row address for accounting) at scanner level,
fragment by fragment, one batch in memory. No vectors, no text, no model, no network, no index write.

    python -u scripts/verify_group3_dense_metadata_coverage.py            # dry run: probe + plan checks only
    python -u scripts/verify_group3_dense_metadata_coverage.py --run      # bounded enumeration + outputs
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import numpy as np  # noqa: E402

from src.eval import dense_metadata_coverage as dm  # noqa: E402
from src.storage import get_storage  # noqa: E402

INDEX_CONFIG = REPO_ROOT / "configs" / "phase_4_4_full_corpus_vector_index.json"
INDEX_SUMMARY = REPO_ROOT / "results" / "phase_4_4_full_corpus_vector_index_summary.json"
CATALOGUE = REPO_ROOT / "configs" / "group3_entity_catalogue_v1.json"
OUT_RESULT = REPO_ROOT / "results" / "group3_b7u2a_dense_metadata_coverage.json"
OUT_INVENTORY = REPO_ROOT / "configs" / "group3_dense_coverage_inventory_v1.json"
OUT_JOIN = REPO_ROOT / "results" / "group3_b7u2a_proposed_catalogue_dense_join.json"


def tree_fingerprint(root: Path) -> str:
    """sha256 over sorted (relative path, size) of every file under the table directory (metadata only)."""
    items = sorted((str(p.relative_to(root)).replace(os.sep, "/"), p.stat().st_size) for p in root.rglob("*") if p.is_file())
    return hashlib.sha256(json.dumps(items).encode("utf-8")).hexdigest()


class LanceSource:
    """Read-only projected scanner over the production table. Fresh handle per version/count probe."""

    def __init__(self, db_path: Path):
        from src.index.lancedb_index_full import open_chunk_table, open_database
        self._open = lambda: open_chunk_table(open_database(db_path))
        self.table = self._open()
        self.root = db_path / "chunks.lance"

    def version(self):
        return self._open().version

    def row_count(self):
        return self._open().count_rows()

    def fingerprint(self):
        return tree_fingerprint(self.root)

    def num_fragments(self):
        st = self.table.stats()
        fs = st["fragment_stats"] if isinstance(st, dict) else st.fragment_stats
        return fs["num_fragments"] if isinstance(fs, dict) else fs.num_fragments

    def query(self):
        # `_rowaddr` must be SELECTED (with_row_address alone does not return it); it is metadata, not a data column.
        return self.table.search().select([*dm.check_projection(dm.ALLOWED_COLUMNS), "_rowaddr"])

    def explain(self):
        return self.query().explain_plan()

    def _batch(self, rb):
        assert set(rb.schema.names) == {"cik", "fiscal_year", "_rowaddr"}, rb.schema.names   # nothing else may arrive
        cik, fy, addr = rb.column("cik"), rb.column("fiscal_year"), rb.column("_rowaddr")
        valid = lambda a: np.asarray(a.is_valid().to_numpy(zero_copy_only=False), dtype=bool)  # noqa: E731
        return dm.ProjectedBatch(
            cik=np.asarray(cik.fill_null(0).to_numpy(zero_copy_only=False)),
            fiscal_year=np.asarray(fy.fill_null(0).to_numpy(zero_copy_only=False)),
            rowaddr=np.asarray(addr.to_numpy(zero_copy_only=False)).astype(np.int64),
            cik_valid=valid(cik), fy_valid=valid(fy), cik_type=str(cik.type), fy_type=str(fy.type))

    def probe(self, n):
        dm.check_batch_size(n)
        return self._batch(next(iter(self.query().to_batches(n))))

    def scan(self, batch_size):
        dm.check_batch_size(batch_size)
        for rb in self.query().to_batches(batch_size):
            yield self._batch(rb)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true", help="perform the bounded enumeration and write outputs")
    ap.add_argument("--batch-size", type=int, default=dm.MAX_BATCH)
    args = ap.parse_args()
    for var in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE"):
        os.environ.setdefault(var, "1")

    cfg = json.loads(INDEX_CONFIG.read_text(encoding="utf-8"))
    summary = json.loads(INDEX_SUMMARY.read_text(encoding="utf-8"))
    from src.artifacts.versioning import compute_index_identity_hash
    if compute_index_identity_hash(cfg["index_identity"]) != cfg["index_identity_hash"] or summary["index_identity_hash"] != cfg["index_identity_hash"]:
        raise SystemExit("STOP: index identity hash mismatch")
    db_path = get_storage().index_dir_full(cfg["phase_4_1_config_hash"], cfg["chunk_config_hash"], cfg["embedding_model"], cfg["embedding_model_revision"])
    src = LanceSource(db_path)
    expected = int(summary["vector_count"])
    plan = src.explain()
    if "projection=[cik, fiscal_year]" not in plan or "row_addr=true" not in plan:
        raise SystemExit(f"STOP: projection not proven at scanner level: {plan!r}")
    print("projection proof:", plan.strip().splitlines()[0][-160:])
    schema = {f.name: str(f.type) for f in src.table.schema if f.name in dm.ALLOWED_COLUMNS}
    print("schema:", schema, "version:", src.version(), "count:", src.row_count(), "expected:", expected)
    if schema != {"cik": "int64", "fiscal_year": "int32"}:
        raise SystemExit("STOP: unexpected cik/fiscal_year physical types")
    if not args.run:
        print("dry run only; pass --run to enumerate")
        return 0

    baseline = dm.read_rss()
    guard = dm.Guard(baseline_rss=baseline, started=time.monotonic())
    res = dm.scan_inventory(src, guard=guard, expected_rows=expected, batch_size=args.batch_size,
                            log=lambda m: print(m, file=sys.stderr, flush=True))
    acc = res.acc
    header = {
        "index_identity_hash": cfg["index_identity_hash"], "table_name": cfg["table_name"],
        "table_version": res.table_version_before, "table_fingerprint_sha256": res.fingerprint_before,
        "row_count_manifest": expected, "rows_scanned": acc.rows, "fy_contract_window": list(dm.FY_WINDOW),
        "columns_read": list(dm.ALLOWED_COLUMNS), "reason_incomplete": res.reason,
        "note": "(cik, fiscal_year) pairs OBSERVED in the indexed chunks. Absence means no indexed chunk, not that no SEC filing exists.",
    }
    inv = dm.inventory_doc(res, header)
    inv_path = dm.write_json_atomic(OUT_INVENTORY, inv)

    cat = json.loads(CATALOGUE.read_text(encoding="utf-8"))
    xbrl_ciks = [int(c) for c in cat["coverage"]]
    cmp = dm.compare_with_xbrl(res, xbrl_ciks)
    years = {}
    cym = dm.cik_year_map(res)
    for c, ys in cym.items():
        for y, k in ys.items():
            d = years.setdefault(y, {"rows": 0, "ciks": 0})
            d["rows"] += k
            d["ciks"] += 1
    dup_pairs = sum(1 for k in acc.pairs.values() if k > 1)
    frag_rows = {str(k): v for k, v in sorted(acc.fragment_rows.items())}
    result = {
        "task": "4.B7u2a", "complete": res.complete, "reason_incomplete": res.reason,
        "index_identity_hash": cfg["index_identity_hash"], "table_version_before": res.table_version_before,
        "table_version_after": res.table_version_after, "count_rows_before": res.count_before, "count_rows_after": res.count_after,
        "row_count_manifest": expected, "fingerprint_before": res.fingerprint_before, "fingerprint_after": res.fingerprint_after,
        "fragments_in_table_stats": res.fragments_expected, "fragments_observed": res.fragments_scanned, "fragment_rows": frag_rows,
        "projection_plan": plan.strip().splitlines()[0], "batch_size": args.batch_size, "probe_batch_size": dm.FIRST_BATCH,
        "rows_scanned": acc.rows, "valid_pair_rows": sum(acc.pairs.values()), "anomalies": dict(acc.anomalies),
        "distinct_ciks": len(cym), "distinct_pairs": len(acc.pairs), "pairs_with_multiple_rows": dup_pairs,
        "fiscal_year_min": min((y for (_c, y) in acc.pairs), default=None), "fiscal_year_max": max((y for (_c, y) in acc.pairs), default=None),
        "per_year": {str(y): v for y, v in sorted(years.items())},
        "resources": {"rss_baseline_bytes": baseline, "peak_rss_increment_bytes": res.peak_rss_increment, "elapsed_s": res.elapsed_s,
                      "limits": {"rss_increment": dm.RSS_INCREMENT_LIMIT, "rss_absolute": dm.RSS_ABSOLUTE_LIMIT, "time_s": dm.TIME_LIMIT_S}},
        "progress": res.progress,
        "catalogue": {"path": "configs/group3_entity_catalogue_v1.json", "file_sha256": dm.sha256_file(CATALOGUE), "checksum": cat["checksum"],
                      "snapshot_date": cat["snapshot_date"]},
        "xbrl_comparison": cmp,
        "xbrl_fiscal_year_range": cat["source"]["xbrl_fiscal_year_range"],
        "outputs": {"inventory": {"path": str(inv_path.relative_to(REPO_ROOT)).replace(os.sep, "/"), "file_sha256": dm.sha256_file(inv_path),
                                  "pairs_sha256": inv["pairs_sha256"]}},
    }
    join = {"task": "4.B7u2a", "kind": "PROPOSED offline join/diff - not integrated", "complete": res.complete,
            "index_identity_hash": cfg["index_identity_hash"], "catalogue_checksum": cat["checksum"],
            "cik_dense_state": {str(c): ("present" if c in cym else ("absent" if res.complete else "unverified")) for c in sorted(xbrl_ciks)},
            "dense_fiscal_years_by_cik": {str(c): sorted(cym[c]) for c in sorted(xbrl_ciks) if c in cym}}
    join_path = dm.write_json_atomic(OUT_JOIN, join)
    result["outputs"]["proposed_join"] = {"path": str(join_path.relative_to(REPO_ROOT)).replace(os.sep, "/"), "file_sha256": dm.sha256_file(join_path)}
    res_path = dm.write_json_atomic(OUT_RESULT, result)
    print(json.dumps({k: v for k, v in result.items() if k not in ("fragment_rows", "progress", "per_year")}, indent=1))
    print("wrote", res_path.name, inv_path.name, join_path.name)
    return 0 if res.complete else 2


if __name__ == "__main__":
    raise SystemExit(main())
