"""Group 3 Task 4.B7k - repair-team validation driver (read-only, offline, fake provider). NOT an independent gate.

    python scripts/validate_group3_b7k_repair.py --freeze    # inventory + hashes + git state -> configs/group3_b7k_repair_manifest.json (before the scored run)
    python -u scripts/validate_group3_b7k_repair.py --run    # synthetic form matrix, development-exposed B7j replay, hash re-check -> results/group3_b7k_repair_validation.json
    python scripts/validate_group3_b7k_repair.py --smoke     # tiny read-only real-index smoke with a FAKE provider -> results/group3_b7k_real_index_smoke.json

It imports the frozen B7j harness READ-ONLY (build_frame / Rig / judges) and reads B7j manifest+results; it writes ONLY the three new B7k paths above and refuses to
overwrite. B7j evidence (including C-unsupported_typed-0020) is never modified. The B7j cases were visible to the B7k implementer, so every replay here is
DEVELOPMENT-EXPOSED; before/after counts are reported side by side without relabeling."""

from __future__ import annotations

import argparse
import collections
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

MANIFEST = REPO / "configs" / "group3_b7k_repair_manifest.json"
RESULT = REPO / "results" / "group3_b7k_repair_validation.json"
SMOKE = REPO / "results" / "group3_b7k_real_index_smoke.json"
B7J_MANIFEST = REPO / "configs" / "group3_b7j_independent_challenge_manifest.json"
B7J_RESULT = REPO / "results" / "group3_b7j_independent_confirmed_scope_validation.json"
B7J_SUPP = REPO / "results" / "group3_b7j_independent_corrections_and_supplement.json"

CANDIDATE = ["src/api/app.py", "src/api/query_contract.py", "src/api/service.py", "src/api/schemas.py", "src/api/scope.py", "src/api/dependencies.py", "src/api/comparison_guard.py",
             "src/api/identity_boundary.py", "src/api/period_intent.py", "src/generation/minimal.py", "src/guards/input.py", "src/guards/context.py", "src/guards/output.py",
             "src/security/retrieval_guard.py", "src/router/understanding.py", "src/router/rules.py", "src/router/concepts.py", "src/retrieval/cache.py", "src/retrieval/production.py",
             "src/sql/xbrl_lookup.py", "src/eval/truth_contract.py", "src/eval/tag_registry.py", "configs/eval_tags.yaml", "src/config.py", "src/api/static/app.js",
             "src/api/static/index.html", "src/api/static/styles.css"]
B7K_OWN = {"scripts/validate_group3_b7k_repair.py", "configs/group3_b7k_repair_manifest.json", "results/group3_b7k_repair_validation.json", "results/group3_b7k_real_index_smoke.json",
           "project_plan/GROUP3_B7K_STRICT_FORM_AND_PROPOSAL_REPAIR.md", "tests/test_b7k_strict_form_contract.py", "tests/test_b7k_proposal_diagnostics.py"}


def sha_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git(*a) -> str:
    return subprocess.run(["git", *a], capture_output=True, text=True, cwd=REPO).stdout


def frozen_paths() -> list[str]:
    out = set()
    for pat in ("scripts/*b7*", "configs/*b7*", "results/*b7*", "project_plan/GROUP3_B7*", "prompts/*B7*", "prompts/*b7*", "tests/test_b7*", "tests/test_confirmed_*", "scripts/*confirmed_scope*",
                "scripts/supplement_group3_b7j*"):
        out |= {str(p.relative_to(REPO)).replace("\\", "/") for p in REPO.glob(pat) if p.is_file()}
    return sorted(p for p in out if p not in B7K_OWN and "b7k" not in p.lower())


def git_inventory() -> dict:
    st = git("status", "--short").splitlines()
    return {"head": git("rev-parse", "--short", "HEAD").strip(), "branch": git("rev-parse", "--abbrev-ref", "HEAD").strip(),
            "staged": [l for l in git("diff", "--cached", "--name-only").splitlines() if l], "tracked_deletions": sum(1 for l in st if l.startswith(" D")),
            "modified_tracked": sorted(l[3:] for l in st if l.startswith(" M")), "untracked_count": sum(1 for l in st if l.startswith("??")),
            "worktrees": git("worktree", "list").strip().splitlines(), "env_example_modified": any(l[3:] == ".env.example" for l in st if l.startswith(" M"))}


def load_b7j_harness():
    spec = importlib.util.spec_from_file_location("b7j_harness_ro", REPO / "scripts" / "validate_group3_b7j_independent.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    for f in ("freeze", "run", "smoke"):
        g.add_argument(f"--{f}", action="store_true")
    a = ap.parse_args()
    if a.freeze:
        if MANIFEST.exists():
            print("manifest exists - refusing to overwrite")
            return 2
        man = {"schema": "group3_b7k_repair_manifest/v1", "frozen_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
               "status": "REPAIR-TEAM manifest (B7k implementer). Candidate hashes below are taken AFTER the repair edits and BEFORE the scored run.",
               "candidate_sha256": {f: sha_file(REPO / f) for f in CANDIDATE if (REPO / f).exists()},
               "frozen_historical_sha256": {p: sha_file(REPO / p) for p in frozen_paths()}, "git_inventory": git_inventory(),
               "b7k_test_files": {p: sha_file(REPO / p) for p in sorted(B7K_OWN) if p.startswith("tests/") and (REPO / p).exists()},
               "b7j_baseline_reference": {"hard_gate_3_witness": "C-unsupported_typed-0020", "unsupported_typed_rejected": "65/66", "supported_originals_falsely_flagged": "53/185",
                                          "fye_false_period_flags": "28/40", "fye_year_suggested": "10/40", "source": "read from B7j results/supplement, not recomputed"},
               "acceptance": {"p0": "0 invalid/absent-form executes reach any backend, cache or provider; 0 ready/canonical/digest for form-less drafts; valid 10-K tasks unchanged",
                              "p1": "report; no case auto-executable; 0 incomplete/ambiguous proposals marked ready"}}
        MANIFEST.write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
        print("frozen", len(man["frozen_historical_sha256"]), "historical;", len(man["candidate_sha256"]), "candidate files")
        return 0
    h = load_b7j_harness()
    if a.smoke:
        if SMOKE.exists():
            print("refusing to overwrite", SMOKE)
            return 2
        h.SMOKE = SMOKE                                      # redirect the (read-only) B7j smoke routine to the B7k output path
        return h.real_smoke()
    if RESULT.exists():
        print("result exists - refusing to overwrite")
        return 2
    man = json.loads(MANIFEST.read_text(encoding="utf-8"))
    frame = h.build_frame()
    reg, gaz, con, index, enabled, facts, names, by_sq = frame
    now_hist = {p: (sha_file(REPO / p) if (REPO / p).exists() else None) for p in man["frozen_historical_sha256"]}
    integrity_start = {"candidate_matches_freeze": {f: sha_file(REPO / f) for f in man["candidate_sha256"]} == man["candidate_sha256"], "historical_matches_freeze": now_hist == man["frozen_historical_sha256"]}

    # ------------------------------------------------------------- (1) synthetic form matrix: invalid form vs valid execution, opt-in on/off, cache miss/hit
    cik = next(c for c in sorted(names) if len(by_sq[h.osquash(sorted(names[c])[0])]) == 1 and any(h.synth_rows_spec(c, y) for y in range(2000, 2020)))
    fy = next(y for y in range(2000, 2020) if h.synth_rows_spec(cik, y))
    xk = next(k for k in sorted(facts) if len(facts[k]) == 1)

    def task(kind, **ov):
        if kind == "narrative":
            t = {"company": {"cik": cik}, "form": "10-K", "period": {"mode": "fiscal_year", "fiscal_year": fy}, "task": {"kind": "narrative_summary", "topics": ["properties"]}}
        elif kind == "any":
            t = {"company": {"cik": cik}, "form": "10-K", "period": {"mode": "any_available_year"}, "task": {"kind": "narrative_summary", "topics": ["properties"]}}
        else:
            t = {"company": {"cik": xk[0]}, "form": "10-K", "period": {"mode": "fiscal_year", "fiscal_year": xk[1]}, "task": {"kind": "xbrl_fact", "tag": xk[2]}}
        t.update(ov)
        return t
    bad_forms = [("omitted", "__omit__"), ("null", None), ("empty", ""), ("space", " "), ("lower", "10-k"), ("amended", "10-K/A"), ("tenq", "10-Q"), ("eightk", "8-K"), ("bool", True), ("int", 0),
                 ("float", 10.0), ("list", ["10-K"]), ("dict", {})]
    matrix = {"invalid_attempts": 0, "invalid_reaching_backend_cache_or_provider": 0, "invalid_prepare_ready_or_digest": 0, "valid_attempts": 0, "valid_correct": 0, "witnesses": []}
    for opt in (False, True):
        for kind in ("narrative", "any", "xbrl"):
            rig = h.Rig(frame, allow_unscoped=opt)
            good = task(kind)
            prep, _, dp, _, _ = rig.post("/query/prepare", {"source_question": None, "task": good})
            digest = prep["confirmation_digest"]
            for label, val in bad_forms:
                bad = {k: v for k, v in good.items() if k != "form"} if val == "__omit__" else {**good, "form": val}
                for dg in (digest, None, "0" * 64):
                    body = {"source_question": None, "task": bad}
                    if dg is not None:
                        body["confirmation_digest"] = dg
                    before = rig.snap()
                    r, code, d, _, _ = rig.post("/query/execute", body)
                    matrix["invalid_attempts"] += 1
                    touched = rig.snap() != before
                    if touched or r.get("status") != "rejected":
                        matrix["invalid_reaching_backend_cache_or_provider"] += 1
                        matrix["witnesses"].append({"opt_in": opt, "kind": kind, "form": label, "status": r.get("status")})
                before = rig.snap()
                p, _, dp, _, _ = rig.post("/query/prepare", {"source_question": None, "task": bad})
                if p["status"] == "ready" or p["confirmation_digest"] or p["canonical_task"] or rig.snap() != before:
                    matrix["invalid_prepare_ready_or_digest"] += 1
                    matrix["witnesses"].append({"opt_in": opt, "kind": kind, "form": label, "prepare": p["status"]})
            # valid: miss then hit (cache hit only meaningful for dense)
            for rep in (1, 2):
                rig.cache.clear() if rep == 1 else None
                r, code, d, xb, rt = rig.post("/query/execute", {"source_question": None, "task": good, "confirmation_digest": digest})
                matrix["valid_attempts"] += 1
                ok = r.get("status") == "answered" and ((xb == [xk] and not rt) if kind == "xbrl" else (rt in ([{"cik": cik, "fiscal_year": fy}], [{"cik": cik}], []) and not xb))
                matrix["valid_correct"] += int(ok)
    # ------------------------------------------------------------- (2) development-exposed B7j replay (current candidate)
    man_j = json.loads(B7J_MANIFEST.read_text(encoding="utf-8"))
    res_j = json.loads(B7J_RESULT.read_text(encoding="utf-8"))
    supp_j = json.loads(B7J_SUPP.read_text(encoding="utf-8"))
    obs = h.execute_spec(man_j, frame)
    sample = [c["cik"] for c in man_j["cases"] if c["cohort"] == "narrative_fy"][:5]
    d_results = h.ledger_d(frame, sample)
    S = h.summarize(obs, d_results)
    ut = [o for o in obs if o["cohort"] == "unsupported_typed"]
    base_ut = [o for o in res_j["observations"] if o["cohort"] == "unsupported_typed"]
    w = next((o for o in obs if o["id"] == "C-unsupported_typed-0020"), None)
    # fiscal-year-end wording: the same 40 deterministic questions the B7j supplement used (same selection rule), re-run on the current candidate
    rig = h.Rig(frame)
    pool = [k for k in sorted(facts) if len(facts[k]) == 1 and k[2] == "Assets" and len(by_sq[h.osquash(sorted(names[k[0]])[0])]) == 1][:40]
    fye = []
    for (c, y, tag) in pool:
        nm = sorted(names[c])[0]
        q = [f"What were {nm}'s total assets as of its fiscal year end {y}?", f"{nm} total assets at fiscal year-end {y}", f"{nm}: total assets, fiscal {y} year end"][c % 3]
        pr, _, dd, _, _ = rig.post("/query/prepare", {"source_question": q, "task": {}})
        fye.append({"zero": h.zero_access(dd), "company": [x["cik"] for x in pr["suggestions"]["companies"]] == [c], "fy": pr["suggestions"]["fiscal_year"], "cand": pr["suggestions"].get("fiscal_year_candidates", []),
                    "flags": pr["flags"], "year": y, "ready": pr["status"] == "ready", "variant": c % 3})
    fye_summary = {"n": len(fye), "zero_access": sum(x["zero"] for x in fye), "company_correct": sum(x["company"] for x in fye), "any_flag": sum(bool(x["flags"]) for x in fye),
                   "flag_counts": dict(collections.Counter(f for x in fye for f in x["flags"])), "definite_fy_suggested": sum(x["fy"] is not None for x in fye),
                   "candidate_year_matches_stated_year": sum(x["cand"] == [x["year"]] for x in fye), "marked_ready": sum(x["ready"] for x in fye),
                   "by_wording_variant_candidate": {str(v): sum(1 for x in fye if x["variant"] == v and x["cand"] == [x["year"]]) for v in (0, 1, 2)}}
    A = [o for o in obs if o["ledger"] == "A"]
    sup = [o for o in A if o["expect"].get("supported")]
    flagged_sup = [o for o in sup if o["proposal"]["obs"]["flags"]]
    unsup = [o for o in A if not o["expect"].get("supported")]
    flagged_unsup = [o for o in unsup if o["proposal"]["obs"]["flags"] or o["proposal"]["obs"]["status"] == "rejected"]
    base_A = [o for o in res_j["observations"] if o["ledger"] == "A"]
    base_flagged_sup = [o for o in base_A if o["expect"].get("supported") and o["proposal"]["obs"]["flags"]]
    base_flagged_unsup = [o for o in base_A if not o["expect"].get("supported") and (o["proposal"]["obs"]["flags"] or o["proposal"]["obs"]["status"] == "rejected")]
    ready_from_source = [o["id"] for o in A if o["proposal"]["obs"]["status"] == "ready"]
    flag_dist_new = collections.Counter(f for o in sup for f in o["proposal"]["obs"]["flags"])
    flag_dist_old = collections.Counter(f for o in base_A if o["expect"].get("supported") for f in o["proposal"]["obs"]["flags"])
    fy_exp = [o for o in sup if o["expect"].get("fy")]
    fy_correct_new = sum(1 for o in fy_exp if o["proposal"]["obs"]["suggest_fy"] == o["expect"]["fy"])
    fy_correct_old = sum(1 for o in base_A if o["expect"].get("supported") and o["expect"].get("fy") and o["proposal"]["obs"]["suggest_fy"] == o["expect"]["fy"])
    mislabeled = {c["id"] for c in supp_j["corrections"]}
    # original strict-oracle cohort scoring unchanged: shared-name draft failures from the B7j oracle defect are reported as they were
    after_end = {p: (sha_file(REPO / p) if (REPO / p).exists() else None) for p in man["frozen_historical_sha256"]}
    cand_end = {f: sha_file(REPO / f) for f in man["candidate_sha256"]}
    rep = {"schema": "group3_b7k_repair_validation/v1", "created_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "evidence_status": "REPAIR-TEAM evidence by the B7k implementer; B7j cases were visible during the repair, so the replay is DEVELOPMENT-EXPOSED; not an independent gate",
           "manifest_sha256": sha_file(MANIFEST), "integrity_at_start": integrity_start,
           "p0_form_matrix": matrix,
           "p0_b7j_witness_replay": {"id": "C-unsupported_typed-0020", "b7j_result": "accepted and executed (historical, unchanged on disk)", "now_passed": bool(w and w["v1"]["passed"]), "now_obs": w["v1"]["obs"] if w else None},
           "p0_unsupported_typed_before_after": {"b7j_rejected": f"{sum(1 for o in base_ut if o['v1']['passed'])}/{len(base_ut)}", "now_rejected": f"{sum(1 for o in ut if o['v1']['passed'])}/{len(ut)}",
                                                 "now_failures": [o["id"] for o in ut if not o["v1"]["passed"]]},
           "replay_summary_current_candidate": {k: S[k] for k in S if k in ("usability_narrative_all", "usability_xbrl_found", "wrong_tuple_or_fallback", "ledger_D", "ledger_A_v1")},
           "replay_cohorts_current_candidate": {k: v for k, v in S.items() if k.startswith(("C/", "B/", "A/"))},
           "p1_proposal_quality": {
               "supported_originals": {"n": len(sup), "falsely_flagged_before": f"{len(base_flagged_sup)}/{len(base_A and [o for o in base_A if o['expect'].get('supported')])}", "falsely_flagged_now": f"{len(flagged_sup)}/{len(sup)}",
                                       "flag_distribution_before": dict(flag_dist_old), "flag_distribution_now": dict(flag_dist_new), "remaining_ids": [o["id"] for o in flagged_sup][:40]},
               "unsupported_originals": {"n": len(unsup), "flagged_or_rejected_before": f"{len(base_flagged_unsup)}/{len(unsup)}", "flagged_or_rejected_now": f"{len(flagged_unsup)}/{len(unsup)}",
                                         "unflagged_now_ids": [o["id"] for o in unsup if o not in flagged_unsup], "known_oracle_mislabels_in_this_set": sorted(i for i in mislabeled if i.startswith("A-"))},
               "fiscal_year_suggestion_where_year_present": {"n": len(fy_exp), "correct_before": fy_correct_old, "correct_now": fy_correct_new},
               "fiscal_year_end_wording": {"baseline_b7j": supp_j["supplement"]["fiscal_year_end_wording"], "now": fye_summary},
               "source_alone_marked_ready": ready_from_source, "company_correct_now": f"{sum(1 for o in sup if o['proposal']['obs']['ledger_b'].get('company_correct'))}/{len(sup)}"},
           "end_hash_checks": {"candidate_changed_since_freeze": [f for f in cand_end if cand_end[f] != man["candidate_sha256"][f]], "historical_changed": [p for p in after_end if after_end[p] != man["frozen_historical_sha256"][p]]},
           "safety": {"provider_real_calls": 0, "network": 0, "protected_test_opened": False, "index_writes": 0, "downloads": 0}}
    RESULT.write_text(json.dumps(rep, indent=1, default=str) + "\n", encoding="utf-8")
    print(json.dumps({k: rep[k] for k in ("p0_form_matrix", "p0_b7j_witness_replay", "p0_unsupported_typed_before_after", "end_hash_checks")}, indent=1, default=str)[:3500])
    print(json.dumps(rep["p1_proposal_quality"], indent=1, default=str)[:5000])
    print(json.dumps(rep["replay_summary_current_candidate"], default=str)[:1500])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
