"""Group 3 Task 4.B7u2 - build the entity catalogue proposal and coverage report.

Reads ONLY local, frozen inputs read-only: data/xbrl.duckdb (submissions, distinct
facts CIKs) and configs/group3_company_aliases.json. No network, no download, no
index read or write (dense membership stays `unverified`), no protected TEST data.

    python -u scripts/build_group3_entity_catalogue.py --write
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import duckdb  # noqa: E402

from src.router import catalogue as cat  # noqa: E402
from src.storage import get_storage  # noqa: E402

LEGACY = REPO_ROOT / "configs" / "group3_company_aliases.json"
OUT_CATALOGUE = REPO_ROOT / "configs" / "group3_entity_catalogue_v1.json"
OUT_REPORT = REPO_ROOT / "results" / "group3_b7u2_catalogue_coverage.json"
DENSE_FY_WINDOW = (1993, 2020)


def build(snapshot_date: str):
    con = duckdb.connect(str(get_storage().xbrl_db), read_only=True)
    rows = [(n, int(c), int(fy) if fy is not None else None) for c, n, fy in
            con.execute("SELECT DISTINCT cik, name, fiscal_year FROM submissions WHERE name IS NOT NULL").fetchall() if n and n.strip()]
    rows.sort(key=lambda r: (r[1], r[0], r[2] or 0))
    sub_ciks = {c for _n, c, _y in rows}
    fact_ciks = {int(c) for (c,) in con.execute("SELECT DISTINCT cik FROM facts").fetchall()}
    fy_min, fy_max = con.execute("SELECT min(fiscal_year), max(fiscal_year) FROM submissions").fetchone()
    pairs = sorted({(n, c) for n, c, _y in rows}, key=lambda p: (p[1], p[0]))
    source = {"source_kind": "sec_xbrl_submissions", "artifact": "data/xbrl.duckdb", "table": "submissions",
              "distinct_cik_name_pairs": len(pairs), "distinct_ciks": len(sub_ciks),
              "pairs_sha256": hashlib.sha256("\n".join(f"{c}\t{n}" for n, c in pairs).encode("utf-8")).hexdigest(),
              "xbrl_fiscal_year_range": [fy_min, fy_max], "facts_distinct_ciks": len(fact_ciks)}
    legacy = json.loads(LEGACY.read_text(encoding="utf-8"))
    quarantined = [*legacy.get("pending", []), *legacy.get("rejected", [])]
    # Both enumerations are complete for the XBRL store (full-table reads); dense is not read.
    coverage = cat.build_coverage(sub_ciks, xbrl_submission_ciks=sub_ciks, xbrl_fact_ciks=fact_ciks, xbrl_complete=True)
    catalogue = cat.build_catalogue(rows, snapshot_date=snapshot_date, source=source, legacy_registry_doc=legacy,
                                    quarantined_seeds=quarantined, coverage=coverage)
    return catalogue, legacy, fy_min, fy_max


def report(catalogue, legacy, fy_min, fy_max):
    a = catalogue.aliases
    by_status, by_type = Counter(x.status for x in a), Counter(x.alias_type for x in a)
    legacy_keys = {e["key"] for e in legacy["approved"]}
    legacy_rows = [x for x in a if x.key in legacy_keys and x.status != "quarantined"]
    idx = cat.CatalogueIndex(catalogue)
    cov = catalogue.coverage.values()
    return {
        "task": "4.B7u2", "catalogue_checksum": catalogue.checksum, "snapshot_date": catalogue.snapshot_date,
        "source": catalogue.source,
        "aliases": {"total": len(a), "by_status": dict(by_status), "by_type": dict(by_type),
                    "shared_normalized_names": sum(1 for k in {x.key for x in a} if len({c for y in a if y.key == k for c in y.ciks}) > 1),
                    "common_word_risk": sum(x.common_word_risk for x in a),
                    "user_facing_ok": sum(x.user_facing_ok for x in a),
                    "with_unknown_effective_dates": sum(x.effective_from is None for x in a)},
        "legacy_31": {"count": len(legacy_rows), "status": dict(Counter(x.status for x in legacy_rows)),
                      "independent_reviewers_min": min((x.independent_review_count for x in legacy_rows), default=0),
                      "note": "development material, not independent truth; none is user-facing until adjudicated by >= "
                              f"{cat.MIN_INDEPENDENT_REVIEWERS} independent reviewers"},
        "quarantined": {"count": by_status["quarantined"], "all_without_cik": all(not x.ciks for x in a if x.status == "quarantined")},
        "coverage": {"ciks": len(catalogue.coverage),
                     "dense": dict(Counter(c.dense for c in cov)),
                     "xbrl_submissions": dict(Counter(c.xbrl_submissions for c in cov)),
                     "xbrl_facts": dict(Counter(c.xbrl_facts for c in cov)),
                     "dense_fiscal_year_window": list(DENSE_FY_WINDOW),
                     "xbrl_fiscal_year_range": [fy_min, fy_max],
                     "caveat": "Dense membership was NOT enumerated (no approved bounded read plan), so every CIK is "
                               "`unverified`. XBRL submissions cover FY"
                               f"{fy_min}-{fy_max}; the dense corpus covers FY{DENSE_FY_WINDOW[0]}-{DENSE_FY_WINDOW[1]}. "
                               "Neither population implies the other."},
        "probe_unknown_entity": idx.suggest("Zzyzx Unlisted Holdings").reasons,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--snapshot-date", default=date.today().isoformat())
    args = parser.parse_args()
    catalogue, legacy, lo, hi = build(args.snapshot_date)
    rep = report(catalogue, legacy, lo, hi)
    print(json.dumps(rep, indent=2, ensure_ascii=False))
    if args.write:
        OUT_CATALOGUE.write_text(json.dumps(catalogue.as_doc(), separators=(",", ":"), ensure_ascii=False) + "\n", encoding="utf-8")
        OUT_REPORT.write_text(json.dumps(rep, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print("wrote", OUT_CATALOGUE.relative_to(REPO_ROOT), OUT_REPORT.relative_to(REPO_ROOT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
