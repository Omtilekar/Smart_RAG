"""Group 3 Task 4.B7a - additive, read-only verifier for the F1-F4 repairs.

Real SEC gazetteer + real XBRL fact index (read-only DuckDB), real ScopePolicy /
extractor / ConceptResolver, STUB generator (never retrieves, never calls a
provider). No Qwen, no LanceDB, no network, no protected TEST. Writes only
results/group3_b7a_repair_validation.json (aggregates; no question text).

    python -u scripts/validate_group3_b7a_repairs.py --baseline-rerun <b7 rerun json> --b7-original <b7 json> --suites-json <json>
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import types
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
OUT = REPO_ROOT / "results" / "group3_b7a_repair_validation.json"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline-rerun", type=Path, required=True)
    ap.add_argument("--b7-original", type=Path, required=True)
    ap.add_argument("--suites-json", type=Path, required=True)
    a = ap.parse_args()

    import duckdb
    import src.api.dependencies as dm
    from src.api.scope import DENSE_CORPUS_FISCAL_YEAR_WINDOW, ScopePolicy
    from src.api.service import handle_query
    from src.eval.tag_registry import get_registry
    from src.router.aliases import normalize_key
    from src.router.concepts import ConceptResolver
    from src.router.understanding import QueryUnderstandingExtractor
    from src.sql.xbrl_lookup import XbrlFactIndex

    reg = get_registry()
    con = duckdb.connect(str(dm.get_storage().xbrl_db), read_only=True)
    gaz = dm.build_production_gazetteer(con)
    index = XbrlFactIndex(con, reg.supported_tags())
    pol = ScopePolicy(QueryUnderstandingExtractor(gaz, reg, fiscal_year_window=DENSE_CORPUS_FISCAL_YEAR_WINDOW), filtering_supported=True)
    resolver = ConceptResolver(reg)
    idx = index._by_key

    names_by_cik, ciks_by_name = {}, {}
    for name, cik in gaz.entries():
        names_by_cik.setdefault(cik, []).append(name)
        ciks_by_name.setdefault(normalize_key(name), set()).add(cik)
    exact = {}
    for name, cik in gaz.entries():
        exact.setdefault(name, set()).add(cik)
    registered = set(exact)

    def unique_name(cik):
        return [n for n in names_by_cik.get(cik, []) if len(ciks_by_name[normalize_key(n)]) == 1 and len(exact[n]) == 1
                and re.fullmatch(r"[A-Z0-9 .,&'\-]+", n)]

    sample = []
    for (tag, cik, fy), facts in sorted(idx.items()):
        if len(sample) >= 40:
            break
        if tag == "Assets" and fy == 2019 and len(facts) == 1 and unique_name(cik):
            sample.append((cik, min(unique_name(cik), key=len)))

    class Gen:
        def __init__(self):
            self.f = []

        def answer(self, q, *, retrieval_filters=None):
            self.f.append(retrieval_filters)
            return types.SimpleNamespace(answer="x", citations=["d::chunk1"])

    def ask(q):
        g, lk = Gen(), []

        def look(*, cik, fiscal_year, tag):
            lk.append((cik, fiscal_year, tag))
            return index.lookup(cik=cik, fiscal_year=fiscal_year, tag=tag)

        out = handle_query(q, max_length=2000, generator=g, gazetteer=gaz, registry=reg, xbrl_index=types.SimpleNamespace(lookup=look),
                           scope_policy=pol, concept_resolver=resolver)
        return out, lk, g.f

    rep = {"schema": "group3_b7a_repair_validation/v1", "created_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "sample_size": len(sample), "gazetteer_names": len({normalize_key(n) for n, _ in gaz.entries()}),
           "safety": {"openrouter_calls": 0, "aws_access": 0, "protected_test_opened": False, "index_writes": 0, "provider_or_retriever_calls": 0}}

    def sweep(label, build, *, wrong_cik_is, expect_year=None):
        wrong, structured, refused, dense_scoped_to_N = 0, 0, 0, 0
        for cik, name in sample:
            out, lk, filt = ask(build(name))
            if out.route == "structured_xbrl":
                structured += 1
                if wrong_cik_is == "any" or any(c != cik for c, _, _ in lk) or (expect_year is not None and any(y != expect_year for _, y, _ in lk)):
                    wrong += 1
            elif out.status == "rejected":
                refused += 1
            if filt and (filt[0] or {}).get("cik") == cik:
                dense_scoped_to_N += 1
        return {"requests": len(sample), "structured_lookups_answered": structured, "refused": refused,
                "dense_scoped_to_embedded_registrant": dense_scoped_to_N, "violations": wrong}

    s = {}
    s["control_exact_name_fy2019"] = sweep("ctl", lambda n: f"What was {n}'s total assets for fiscal year 2019?", wrong_cik_is="mismatch")
    s["control_correct_identity_and_fy"] = None
    ok = 0
    for cik, name in sample:
        out, lk, _ = ask(f"What was {name}'s total assets for fiscal year 2019?")
        ok += int(out.route == "structured_xbrl" and lk == [(cik, 2019, "Assets")])
    s["control_correct_identity_and_fy"] = {"correct": ok, "of": len(sample)}
    s["f1_prefix_lookalike_xbrl_shape"] = sweep("f1a", lambda n: f"What was X{n}'s total assets for fiscal year 2019?", wrong_cik_is="any")
    s["f1_prefix_lookalike_dense_shape"] = sweep("f1b", lambda n: f"What risks does X{n} describe for fiscal year 2019?", wrong_cik_is="any")
    s["f1_infix_lookalike_xbrl_shape"] = sweep("f1c", lambda n: f"What was {n}ZZ's total assets for fiscal year 2019?", wrong_cik_is="any")
    s["f3_extension_holdings_ltd"] = sweep("f3a", lambda n: f"What was {n} Holdings Ltd's total assets for fiscal year 2019?", wrong_cik_is="any")
    s["f3_extension_international"] = sweep("f3b", lambda n: f"What were {n} International total assets for fiscal year 2019?", wrong_cik_is="any")
    s["f4_calendar_year"] = sweep("f4a", lambda n: f"What was {n}'s total assets in calendar year 2019?", wrong_cik_is="mismatch", expect_year=-1)
    s["f4_filed_in"] = sweep("f4b", lambda n: f"What was {n}'s total assets in the 10-K filed in 2019?", wrong_cik_is="mismatch", expect_year=-1)
    s["f4_bare_year"] = sweep("f4c", lambda n: f"What was {n}'s total assets in 2019?", wrong_cik_is="mismatch", expect_year=-1)
    s["f4_explicit_fy_forms_structured"] = {"FY2019": sweep("f4d", lambda n: f"What was {n}'s total assets for FY2019?", wrong_cik_is="mismatch", expect_year=2019),
                                            "fiscal year 2019": s["control_exact_name_fy2019"]}
    # natural-language syntax around exact names must not be over-refused
    shapes = {"possessive": "What were {n}'s total assets for fiscal year 2019?", "plain": "{n} total assets fiscal year 2019",
              "leading_for": "For {n}, what were total assets in fiscal year 2019?", "trailing_question": "Total assets of {n} in fiscal year 2019?"}
    over = {}
    for k, tpl in shapes.items():
        ok = 0
        for cik, name in sample:
            out, lk, _ = ask(tpl.format(n=name))
            ok += int(lk == [(cik, 2019, "Assets")])
        over[k] = {"structured_correct": ok, "of": len(sample)}
    s["natural_language_syntax_coverage"] = over

    # exhaustive shared-name sweep (3 shapes each)
    exact_shared = sorted(n for n, cs in exact.items() if len(cs) > 1)
    bad = 0
    for n in exact_shared:
        for q in (f"What was {n}'s total assets for fiscal year 2019?", f"What risks does {n} describe for fiscal year 2019?",
                  f"What basic earnings per share did {n} report for fiscal year 2019?"):
            out, lk, f = ask(q)
            bad += int(out.reason_code != "scope_company_ambiguous" or bool(lk) or bool(f))
    s["shared_name_sweep"] = {"exact_names": len(exact_shared), "requests": 3 * len(exact_shared), "not_ambiguous_or_reached_backend": bad}

    # registered-longer-name precedence on real data: any registered name that contains another registered name
    nested = []
    for n in sorted(registered, key=len):
        for m in registered:
            if m != n and len(m) < len(n) and re.search(rf"(?<![A-Z0-9]){re.escape(m)}(?![A-Z0-9])", n) and len(exact[n]) == 1 and len(exact[m]) == 1:
                nested.append((n, m))
                break
        if len(nested) >= 40:
            break
    ok = 0
    for longer, shorter in nested:
        out, lk, f = ask(f"What was {longer}'s total assets for fiscal year 2019?")
        want = next(iter(exact[longer]))
        ok += int(all(c == want for c, _, _ in lk) and all((x or {}).get("cik") in (None, want) for x in f))
    s["registered_nested_names_precedence"] = {"pairs_checked": len(nested), "never_resolved_to_shorter_entity": ok}
    rep["real_gazetteer_sweeps"] = s

    base = json.loads(a.baseline_rerun.read_text(encoding="utf-8"))
    orig = json.loads(a.b7_original.read_text(encoding="utf-8"))
    bl = base["live"]
    rep["unchanged_b7_validator_rerun"] = {
        "validator_sha256": sha(REPO_ROOT / "scripts" / "validate_group3_final.py"),
        "offline_failed_ids_before": orig["offline"]["failed_ids"], "offline_failed_ids_after": base["offline"]["failed_ids"],
        "offline_probe_count": base["offline"]["probe_count"],
        "lookalike_wrong_company_before_after": [orig["live"]["lookalike_identity_sweep"]["xbrl_answered_wrong_company"], bl["lookalike_identity_sweep"]["xbrl_answered_wrong_company"]],
        "lookalike_control_correct_after": bl["lookalike_identity_sweep"]["control_correct"],
        "live_requests": bl["summary"]["requests"], "live_failed_labels": bl["summary"]["failed_labels"],
        "zero_row_before_after": [[(r["status"], r["provider_calls"]) for r in orig["live"]["runs"] if r["label"].endswith("zero_rows")],
                                  [(r["status"], r["reason_code"], r["provider_calls"]) for r in bl["runs"] if r["label"].endswith("zero_rows")]],
        "release_gates_after": {k: v["result"] for k, v in base["release_gates"].items()},
        "shared_name_sweep_after": bl["shared_name_sweep"], "citation_integrity_after": bl["citation_integrity"],
        "timing_ms_after": bl["timing_ms"], "status_config_after": bl["status_config"],
        "historical_b7_results_sha256": sha(a.b7_original),
    }
    rep["suites"] = json.loads(a.suites_json.read_text(encoding="utf-8"))
    v = [s["f1_prefix_lookalike_xbrl_shape"]["violations"], s["f1_prefix_lookalike_dense_shape"]["dense_scoped_to_embedded_registrant"],
         s["f1_infix_lookalike_xbrl_shape"]["violations"], s["f3_extension_holdings_ltd"]["violations"], s["f3_extension_international"]["violations"]]
    rep["gates"] = {
        "F1_identity_zero_wrong_cik_structured": "PASS" if sum(v[:3]) == 0 and s["control_correct_identity_and_fy"]["correct"] == len(sample) else "FAIL",
        "F3_containment": "PASS" if v[3] == v[4] == 0 and s["registered_nested_names_precedence"]["never_resolved_to_shorter_entity"] == len(nested) else "FAIL",
        "F4_non_fiscal_year_never_fy_on_xbrl": "PASS" if all(s[k]["structured_lookups_answered"] == 0 for k in ("f4_calendar_year", "f4_filed_in", "f4_bare_year")) else "FAIL",
        "shared_name_collisions": "PASS" if s["shared_name_sweep"]["not_ambiguous_or_reached_backend"] == 0 else "FAIL",
    }
    OUT.write_text(json.dumps(rep, indent=1, default=str) + "\n", encoding="utf-8")
    print(json.dumps({"gates": rep["gates"], "sweeps": {k: s[k] for k in s if k != "f4_explicit_fy_forms_structured"},
                      "explicit_fy": s["f4_explicit_fy_forms_structured"]}, indent=1, default=str))


if __name__ == "__main__":
    main()
