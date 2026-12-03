"""Group 3 Task 4.B5 - build the approved company-alias registry.

Reads reviewer seeds (configs/group3_company_alias_seeds.json) and the LOCAL
SEC XBRL `submissions` table (read-only DuckDB), re-verifies every seed with
automatic gates, and writes configs/group3_company_aliases.json with
approved / pending / rejected lists. No network, no DB writes.

    python -u scripts/build_group3_company_aliases.py --write
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import duckdb  # noqa: E402

from src.router import aliases as al  # noqa: E402
from src.storage import get_storage  # noqa: E402

SEEDS = REPO_ROOT / "configs" / "group3_company_alias_seeds.json"
OUT = REPO_ROOT / "configs" / "group3_company_aliases.json"
REVIEWER = "developer review (Claude Code session); not independent human adjudication"


def load_official(con):
    pairs = [(n, int(c)) for c, n in con.execute("SELECT DISTINCT cik, name FROM submissions WHERE name IS NOT NULL").fetchall()
             if n and n.strip()]
    pairs.sort(key=lambda p: (p[1], p[0]))
    return pairs


def source_fingerprint(con, pairs):
    h = hashlib.sha256("\n".join(f"{c}\t{n}" for n, c in pairs).encode("utf-8")).hexdigest()
    return {"source_kind": "sec_xbrl_submissions", "artifact": "data/xbrl.duckdb", "table": "submissions",
            "distinct_cik_name_pairs": len(pairs), "distinct_ciks": len({c for _n, c in pairs}), "pairs_sha256": h}


def gate(seed, by_key, names_by_cik, ciks_by_name):
    """Returns (cik, observed_name, failures)."""
    key = al.normalize_key(seed["alias"])
    canon_key = al.normalize_key(seed["canonical_name"])
    ciks = sorted(by_key.get(canon_key, ()))
    fails = []
    if len(ciks) != 1:
        fails.append("canonical_name_not_unique_cik" if ciks else "canonical_name_not_found")
        return None, None, fails
    cik = ciks[0]
    observed = sorted(n for n in names_by_cik[cik] if al.normalize_key(n) == canon_key)[0]
    if len(key) < al.MIN_ALIAS_KEY_CHARS or key.isdigit():
        fails.append("alias_too_short_or_numeric")
    if key in by_key:
        fails.append("alias_collides_with_official_name")
    padded = f" {key} "
    others = sorted((k, sorted(v)) for k, v in by_key.items() if padded in f" {k} " and set(v) - {cik})
    if others:
        fails.append(f"alias_contained_in_other_registrant ({len(others)} names, e.g. {others[0][0]!r})")
    return cik, observed, fails


def build():
    con = duckdb.connect(str(get_storage().xbrl_db), read_only=True)
    pairs = load_official(con)
    fp = source_fingerprint(con, pairs)
    by_key, names_by_cik, ciks_by_name = defaultdict(set), defaultdict(set), defaultdict(set)
    for n, c in pairs:
        by_key[al.normalize_key(n)].add(c)
        names_by_cik[c].add(n)
    years = {c: (lo, hi) for c, lo, hi in con.execute("SELECT cik, min(fiscal_year), max(fiscal_year) FROM submissions GROUP BY cik").fetchall()}
    seeds = json.loads(SEEDS.read_text(encoding="utf-8"))["seeds"]
    approved, pending, rejected = [], [], []
    for s in seeds:
        base = {"alias": s["alias"], "key": al.normalize_key(s["alias"]), "canonical_name": s["canonical_name"],
                "alias_type": s["alias_type"], "reviewer_reason": s["reason"]}
        if s["decision"] != "approve":
            pending.append({**base, "review": {"status": "pending", "reviewer": REVIEWER}})
            continue
        cik, observed, fails = gate(s, by_key, names_by_cik, ciks_by_name)
        if fails:
            rejected.append({**base, "review": {"status": "rejected_by_gate", "reviewer": REVIEWER, "failed_gates": fails}})
            continue
        approved.append({
            "alias": s["alias"], "key": base["key"], "cik": cik, "canonical_name": observed, "alias_type": s["alias_type"],
            "provenance": {"source_kind": fp["source_kind"], "artifact": fp["artifact"], "table": fp["table"],
                           "lookup": {"cik": cik, "name": observed}, "observed_names_for_cik": sorted(names_by_cik[cik]),
                           "xbrl_fiscal_year_range": list(years.get(cik, (None, None))),
                           "year_scope": "cik-scoped; no effective dates; says nothing about dense-index coverage for any fiscal year"},
            "review": {"status": "approved", "reviewer": REVIEWER, "rationale": s["reason"],
                       "non_confusability": f"alias key {base['key']!r} is not an official name and is not a whole-token part of any other "
                                            f"CIK's name among {len(pairs)} (cik, name) rows"},
        })
    approved.sort(key=lambda e: e["key"])
    doc = {"format": al.REGISTRY_FORMAT, "version": al.REGISTRY_VERSION, "checksum": al.compute_checksum(approved),
           "source": fp, "built_by": "scripts/build_group3_company_aliases.py", "approved": approved,
           "pending": pending, "rejected": rejected}
    return doc, pairs


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    doc, pairs = build()
    al.CompanyAliasResolver(pairs, al.load_registry(doc))  # full self-check against the same official data
    print(f"approved={len(doc['approved'])} pending={len(doc['pending'])} rejected_by_gate={len(doc['rejected'])} checksum={doc['checksum'][:16]}")
    for r in doc["rejected"]:
        print("  rejected:", r["alias"], "->", r["review"]["failed_gates"][0])
    if args.write:
        OUT.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print("wrote", OUT.relative_to(REPO_ROOT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
