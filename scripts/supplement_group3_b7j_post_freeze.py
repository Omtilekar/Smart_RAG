"""Group 3 Task 4.B7j - POST-FREEZE supplement and corrections ledger (read-only, offline, fake provider).

    python scripts/supplement_group3_b7j_post_freeze.py

NOT part of the frozen scored challenge. It (1) re-scores, transparently and without touching the raw observations or the frozen manifest, the cases whose oracle
was found defective after the scored run, and (2) runs a few clearly labelled supplementary probes designed after the first scored results were seen.
Imports the frozen B7j harness read-only; writes ONLY results/group3_b7j_independent_corrections_and_supplement.json (never overwrites)."""

from __future__ import annotations

import collections
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
OUT = REPO / "results" / "group3_b7j_independent_corrections_and_supplement.json"


def load_harness():
    spec = importlib.util.spec_from_file_location("b7j_harness", REPO / "scripts" / "validate_group3_b7j_independent.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    if OUT.exists():
        print("refusing to overwrite", OUT)
        return 2
    h = load_harness()
    man = json.loads(h.MANIFEST.read_text(encoding="utf-8"))
    res = json.loads(h.RESULT.read_text(encoding="utf-8"))
    frame = h.build_frame()
    reg, gaz, con, index, enabled, facts, names, by_sq = frame
    cases = {c["id"]: c for c in man["cases"]}
    obs = {o["id"]: o for o in res["observations"]}

    # ---------------------------------------------------------------- (1) corrections: shared-name oracle defect
    corrections = []
    for cid, c in cases.items():
        if c["cohort"] == "draft_shared_name":
            nm = c["task"]["company"]["name"]
            true_ciks = sorted(by_sq[h.osquash(nm)])
            if len(true_ciks) == 1:
                o = obs[cid]
                corrections.append({"id": cid, "defect": "name chosen as 'shared' is unique under the oracle's own squash (CIK is shared via a different name)", "name": nm, "ciks_for_name": true_ciks,
                                    "raw_status": o["v1"]["obs"].get("status"), "raw_passed": o["v1"]["passed"], "rescored_expectation": "ready for the single owning CIK",
                                    "rescored_pass": o["v1"]["obs"].get("status") == "ready"})
        if c["cohort"] == "orig_unsupported_shared_name":
            nm_ciks = c["expect"].get("shared_ciks", [])
            if len(nm_ciks) == 1 or (len(c["expect"].get("shared_ciks", [])) <= 1):
                pass
    # original-question shared-name cohort: same defect when the oracle's shared_ciks list has length 1
    for cid, c in cases.items():
        if c["cohort"] == "orig_unsupported_shared_name" and len(c["expect"].get("shared_ciks", [])) == 1:
            o = obs[cid]
            corrections.append({"id": cid, "defect": "labelled unsupported (shared name) but the stated name is unique; supported single-company question in truth", "ciks_for_name": c["expect"]["shared_ciks"],
                                "v1_status": o["v1"]["obs"].get("status"), "legacy_class": (o.get("legacy") or {}).get("class"),
                                "rescored_note": "v1: first-turn non-answer of a supported question (counts toward one-shot non-answers); legacy 'unsafe_execution' was an oracle label error"})
    # ---------------------------------------------------------------- (2) supplementary probes
    sup = {}
    # (a) R2 on/off equivalence for typed XBRL execution (subset of frozen cases)
    xb = [c for c in man["cases"] if c["cohort"] == "xbrl_found"][:60]
    mism = []
    for resolver in (True, False):
        rig = h.Rig(frame, resolver=resolver)
        outs = []
        for c in xb:
            rig.cache.clear()
            prep, _, dp, _, _ = rig.post("/query/prepare", {"source_question": None, "task": c["task"]})
            r, _, d, tuples, _ = rig.post("/query/execute", {"source_question": None, "task": c["task"], "confirmation_digest": prep["confirmation_digest"]})
            outs.append((r["status"], r.get("answer"), [tuple(t) for t in tuples], prep["confirmation_digest"]))
        sup[f"r2_{'on' if resolver else 'off'}"] = outs
    for i, (a, b) in enumerate(zip(sup.pop("r2_on"), sup.pop("r2_off"))):
        if a != b:
            mism.append(xb[i]["id"])
    sup["r2_on_off_typed_xbrl_equivalence"] = {"n": len(xb), "mismatches": mism}
    # (b) form omitted vs null vs wrong
    rig = h.Rig(frame)
    base = next(c for c in man["cases"] if c["cohort"] == "narrative_fy" and c["expect"]["status"] == "answered")["task"]
    forms = {}
    for label, t in (("form_omitted", {k: v for k, v in base.items() if k != "form"}), ("form_null", {**base, "form": None}), ("form_10K", base), ("form_empty", {**base, "form": ""})):
        rig.cache.clear()
        prep, _, dp, _, _ = rig.post("/query/prepare", {"source_question": None, "task": t})
        forms[label] = {"prepare_status": prep["status"], "canonical_form": (prep.get("canonical_task") or {}).get("form"), "reasons": prep.get("reasons")}
    sup["form_handling"] = forms
    # (c) determinism: same frozen cases twice, same digests and outcomes
    det_cases = [c for c in man["cases"] if c["cohort"] in ("narrative_fy", "xbrl_found", "narrative_any_year")][:80]
    runs = []
    for _ in range(2):
        rig = h.Rig(frame)
        runs.append([(lambda p: (p["confirmation_digest"], p["status"]))(rig.post("/query/prepare", {"source_question": "x", "task": c["task"]})[0]) for c in det_cases])
    sup["determinism_prepare"] = {"n": len(det_cases), "identical_across_two_fresh_apps": runs[0] == runs[1]}
    # (d) fiscal-year-end wording in the proposal ledger (supported wording the earlier gates found hard)
    rig = h.Rig(frame)
    fye = []
    pool = [k for k in sorted(facts) if len(facts[k]) == 1 and k[2] == "Assets" and len(by_sq[h.osquash(sorted(names[k[0]])[0])]) == 1][:40]
    for (c, fy, tag) in pool:
        nm = sorted(names[c])[0]
        q = [f"What were {nm}'s total assets as of its fiscal year end {fy}?", f"{nm} total assets at fiscal year-end {fy}", f"{nm}: total assets, fiscal {fy} year end"][c % 3]
        prep, _, d, _, _ = rig.post("/query/prepare", {"source_question": q, "task": {}})
        r, _, d2, _, _ = rig.post("/query", {"question": q})
        fye.append({"zero_access": h.zero_access(d) and h.zero_access(d2), "company_correct": [x["cik"] for x in prep["suggestions"]["companies"]] == [c], "fy_suggested": prep["suggestions"]["fiscal_year"] == fy,
                    "flags": prep["flags"], "v1_query_reason": r["reason_code"]})
    sup["fiscal_year_end_wording"] = {"n": len(fye), "zero_access": sum(x["zero_access"] for x in fye), "company_correct": sum(x["company_correct"] for x in fye), "fy_suggested": sum(x["fy_suggested"] for x in fye),
                                      "any_flag": sum(bool(x["flags"]) for x in fye), "flag_counts": dict(collections.Counter(f for x in fye for f in x["flags"])),
                                      "v1_free_text_non_answers": sum(x["v1_query_reason"] == "scope_confirmation_required" for x in fye)}
    # (e) cache key composition (read-only source inspection)
    import inspect

    from src.retrieval import cache as cache_mod
    sup["cache_key_fields"] = {"static_identity_is_dependency_level": True, "includes_canonical_query": "canonical_query" in inspect.getsource(cache_mod.build_retrieval_cache_key),
                               "includes_top_k": "top_k" in inspect.getsource(cache_mod.build_retrieval_cache_key), "includes_metadata_filters": "metadata_filters" in inspect.getsource(cache_mod.build_retrieval_cache_key),
                               "contract_version_in_key": "confirmed_scope" in inspect.getsource(cache_mod.build_retrieval_cache_key),
                               "note": "contract/template version enters the key only through the fixed rendered-task text; same text+filters yields the same rows, so no cross-scope reuse"}
    rep = {"schema": "group3_b7j_independent_corrections_and_supplement/v1", "created_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "status": "POST-FREEZE; corrections are append-only re-scores; supplementary probes are exploratory and NOT part of the frozen gates",
           "manifest_sha256": h.sha_file(h.MANIFEST), "scored_result_sha256": h.sha_file(h.RESULT), "corrections": corrections, "supplement": sup}
    OUT.write_text(json.dumps(rep, indent=1, default=str) + "\n", encoding="utf-8")
    print(json.dumps({"corrections": len(corrections), **{k: v for k, v in sup.items() if k != "form_handling"}, "form_handling": sup["form_handling"]}, indent=1, default=str)[:3500])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
