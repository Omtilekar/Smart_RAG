"""Read-only production smoke, reusing the frozen B7d fake-provider harness.

No evaluation datasets are opened. HF is offline; DuckDB opens read-only;
the existing production constructor supplies the cached Qwen model and index.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "results/group3_b7i_live.json")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("output already exists; use a new path")
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"

    import duckdb
    from scripts.validate_group3_b7d_independent import live_smoke
    from src.config import get_settings
    from src.eval.tag_registry import get_registry
    from src.storage import get_storage

    settings = get_settings()
    assert settings.dense_retriever_mode == "production"
    assert not settings.allow_unscoped_dense_search
    assert settings.concept_matching_r2
    paths = sorted((ROOT / "src").rglob("*.py"))
    hashes = lambda: {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    before = hashes()
    # These familiar registrants are smoke fixtures, not a held-out company sample.
    with duckdb.connect(str(get_storage().xbrl_db), read_only=True) as con:
        rows = con.execute("SELECT DISTINCT cik, name FROM submissions WHERE cik IN (320193,789019,1652044) AND name IS NOT NULL ORDER BY cik,name").fetchall()
    names = {}
    for cik, name in rows:
        names.setdefault(cik, name)
    assert names
    result = live_smoke({"sample": [{"cik": cik, "fiscal_year": 2019} for cik in names]}, names, get_registry())
    after = hashes()
    result.update(source_hashes=before, source_unchanged=before == after,
                  evidence_kind="implementation-team smoke; real read-only backend; fake provider",
                  protected_test_access=False, network_generation_calls=0, hf_offline=True)
    with args.output.open("x", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    assert before == after, "candidate changed during smoke"
    assert "blocked" not in result, result.get("blocked")
    requests = result["requests"]
    refusals = [r for r in requests if r["kind"] == "refusal"]
    structured = [r for r in requests if r["kind"] == "xbrl"]
    assert all(r["status"] == "rejected" and r["provider_calls"] == r["retrieves"] == 0 and not r["lookups"] for r in refusals)
    assert all(r["expected_tuple_exact"] for r in structured)
    assert all(r["evidence_scope_matches_filter"] is not False for r in requests)
    print(json.dumps({"requests": len(requests), "refusals": len(refusals), "exact_structured": len(structured), "source_unchanged": True, "output": str(args.output)}))


if __name__ == "__main__":
    main()
