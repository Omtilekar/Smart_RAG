"""B7v Group 3 engineering-closure builder. READ-ONLY with respect to the repository: it only reads files and runs read-only git queries, and writes NEW B7v output files.

    python scripts/build_group3_b7v_closure.py bom
    python scripts/build_group3_b7v_closure.py disposition --fresh-full PATH --fresh-summary PATH --focused PATH --t1 PATH --t2 PATH --r02 PATH
    python scripts/build_group3_b7v_closure.py gates

It never runs `git add/commit/tag/push/reset/clean/checkout/restore`, never opens the index or protected TEST data, never writes outside results/group3_b7v_*.json.
The commit PLAN it emits is text for a later, separately authorized action; nothing here executes it.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata as md
import inspect
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

BOM_OUT = ROOT / "results" / "group3_b7v_candidate_bill_of_materials.json"
DISP_OUT = ROOT / "results" / "group3_b7v_regression_disposition.json"
GATE_OUT = ROOT / "results" / "group3_b7v_release_gate_matrix.json"
B7U5_MANIFEST = ROOT / "configs" / "group3_b7u5_audit_manifest.json"
B7U1A = ROOT / "results" / "group3_b7u1a_checkpoint_manifest.json"

SCOPE = [  # (glob, role)
    ("src/**/*.py", "live code"), ("src/api/static/*", "ui"), ("configs/*", "config"), ("tests/**/*.py", "test"), ("scripts/**/*.py", "script"),
    ("results/group3_*", "evidence"), ("results/phase_4_4_full_corpus_vector_index_summary.json", "index manifest"), ("project_plan/GROUP3_*.md", "report"),
    ("prompts/task_4.B7*.md", "task prompt"), ("pyproject.toml", "build config"), ("requirements*.txt", "build config"), ("pytest.ini", "build config"),
]
EXCLUDE = ("__pycache__", ".pyc", ".env", ".tmp")


def sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def git(*a) -> str:
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout


def utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def iter_scope():
    seen = {}
    for pat, role in SCOPE:
        for p in ROOT.glob(pat):
            rel = p.relative_to(ROOT).as_posix()
            # the B7v closure outputs themselves are NOT in the BOM (self-reference); the closure report hashes them in its deliverables table
            if p.is_file() and not any(x in rel for x in EXCLUDE) and "b7v" not in rel.lower() and rel not in seen:
                seen[rel] = role
    return dict(sorted(seen.items()))


def effective_defaults() -> dict:
    import src.api.app as app_module
    from src.api import request_boundary as rb
    sig = inspect.signature(app_module.create_app)
    cfg = rb.BoundaryConfig()
    ls = (ROOT / "src" / "api" / "local_server.py").read_text(encoding="utf-8")
    return {
        "create_app.query_contract_default": sig.parameters["query_contract"].default, "QUERY_CONTRACTS": list(app_module.QUERY_CONTRACTS), "DEFAULT_REQUEST_BOUNDARY": app_module.DEFAULT_REQUEST_BOUNDARY,
        "request_boundary_off": "test-only; refused when real dependencies are built (dependencies=None)",
        "local_server": {"default_host": re.search(r'"--host", default="([^"]+)"', ls).group(1), "default_port": int(re.search(r'"--port", type=int, default=(\d+)', ls).group(1)),
                         "default_query_contract": re.search(r'"--query-contract", default="([^"]+)"', ls).group(1), "workers": 1, "non_loopback_host": "refused (exit 2)"},
        "BoundaryConfig": {"max_body_bytes": cfg.max_body_bytes, "max_json_depth": cfg.max_json_depth, "session_ttl_s": cfg.session_ttl_s, "max_sessions": cfg.max_sessions,
                           "session_issue_per_min": cfg.session_issue_per_min, "plan_ttl_s": cfg.plan_ttl_s, "max_plans": cfg.max_plans, "max_pending_per_session": cfg.max_pending_per_session,
                           "execution_timeout_s": cfg.execution_timeout_s, "exec_per_min": cfg.exec_per_min, "prepare_per_min": cfg.prepare_per_min, "max_inflight_exec": cfg.max_inflight_exec,
                           "require_loopback_client": cfg.require_loopback_client},
        "app_paths": {"CATALOGUE_PATH": Path(app_module.CATALOGUE_PATH).relative_to(ROOT).as_posix(), "INVENTORY_PATH": Path(app_module.INVENTORY_PATH).relative_to(ROOT).as_posix()}}


def data_identities() -> dict:
    cat = json.loads((ROOT / "configs/group3_entity_catalogue_v1.json").read_text(encoding="utf-8"))
    inv = json.loads((ROOT / "configs/group3_dense_coverage_inventory_v1.json").read_text(encoding="utf-8"))
    idx = json.loads((ROOT / "configs/phase_4_4_full_corpus_vector_index.json").read_text(encoding="utf-8"))
    summ = json.loads((ROOT / "results/phase_4_4_full_corpus_vector_index_summary.json").read_text(encoding="utf-8"))
    tags = ROOT / "configs" / "eval_tags.yaml"
    return {"catalogue": {"file": "configs/group3_entity_catalogue_v1.json", "file_sha256": sha(ROOT / "configs/group3_entity_catalogue_v1.json"), "checksum": cat["checksum"], "snapshot_date": cat["snapshot_date"],
                          "version": cat["version"]},
            "dense_inventory": {"file": "configs/group3_dense_coverage_inventory_v1.json", "file_sha256": sha(ROOT / "configs/group3_dense_coverage_inventory_v1.json"), "pairs_sha256": inv["pairs_sha256"],
                                "complete": inv["complete"], "index_identity_hash": inv["index_identity_hash"], "table_version": inv["table_version"], "row_count": inv["row_count_manifest"],
                                "distinct_pairs": len(inv["pairs"]), "distinct_ciks": len({p[0] for p in inv["pairs"]})},
            "tag_registry": {"file": "configs/eval_tags.yaml", "file_sha256": sha(tags) if tags.exists() else None},
            "alias_registry": {"file": "configs/group3_company_aliases.json", "file_sha256": sha(ROOT / "configs/group3_company_aliases.json")},
            "index_manifest": {"config": "configs/phase_4_4_full_corpus_vector_index.json", "config_sha256": sha(ROOT / "configs/phase_4_4_full_corpus_vector_index.json"), "index_identity_hash": idx["index_identity_hash"],
                               "summary": "results/phase_4_4_full_corpus_vector_index_summary.json", "summary_sha256": sha(ROOT / "results/phase_4_4_full_corpus_vector_index_summary.json"),
                               "vector_count": summ["vector_count"], "note": "the 10.49M-row index itself is NOT part of the bill of materials and is not copied; it is reconstructed only by the frozen build."}}


def build_bom():
    scope = iter_scope()
    tracked = set(git("ls-files").splitlines())
    head = set(git("ls-tree", "-r", "--name-only", "HEAD").splitlines())
    st = {}
    for l in git("status", "--porcelain=v1", "-uall").splitlines():
        st[l[3:].strip().strip('"')] = l[:2]
    paths = list(scope)
    ign = set(subprocess.run(["git", "check-ignore", "--stdin"], cwd=ROOT, input="\n".join(paths), capture_output=True, text=True).stdout.splitlines())
    man5 = json.loads(B7U5_MANIFEST.read_text(encoding="utf-8"))
    cand5 = man5["candidate"]["files"]
    cp = json.loads(B7U1A.read_text(encoding="utf-8"))
    cp_by = {f["path"]: f for f in cp["files"]}
    cpdir = ROOT / "artifacts" / "group3_b7u1a_checkpoint" / sorted(os.listdir(ROOT / "artifacts" / "group3_b7u1a_checkpoint"))[0]
    cp_snapshot_ok = sum(1 for f in cp["files"] if (cpdir / f["snapshot_relpath"]).is_file() and sha(cpdir / f["snapshot_relpath"]) == f["sha256"])
    files = []
    for rel, role in scope.items():
        p = ROOT / rel
        s = sha(p)
        code = st.get(rel)
        gstat = "ignored" if rel in ign else ("untracked" if code == "??" else ("tracked_modified" if rel in tracked and code and code.strip() else ("tracked_clean" if rel in tracked else "untracked")))
        if rel in cand5:
            prov = "B7u5 frozen candidate"
        elif rel in cp_by:
            prov = "B7u1a checkpoint (unchanged since)" if cp_by[rel]["sha256"] == s else "B7u1a checkpoint (modified in a later task)"
        elif rel in head and gstat == "tracked_clean":
            prov = "tracked in HEAD, unmodified"
        else:
            tags = ", ".join(sorted(set(re.findall(r"b7u\d+a?", rel.lower()))) or ["no task tag"])
            prov = f"created or changed after the B7u1a checkpoint (by file name: {tags})"
        files.append({"path": rel, "role": role, "git_status": gstat, "in_head": rel in head, "size": p.stat().st_size, "sha256": s, "provenance": prov})
    lines = "\n".join(f"{f['path']}\t{f['sha256']}" for f in files)
    bom_digest = hashlib.sha256(lines.encode("utf-8")).hexdigest()
    cand_diff = [f for f, h in cand5.items() if not (ROOT / f).is_file() or sha(ROOT / f) != h]
    cand_digest = hashlib.sha256("\n".join(f"{k}\t{v}" for k, v in sorted(cand5.items())).encode()).hexdigest()
    cp_cmp = {"unchanged": [], "changed_later": [], "missing_live": []}
    for f in cp["files"]:
        live = ROOT / f["path"]
        if not live.is_file():
            cp_cmp["missing_live"].append(f["path"])
        elif sha(live) == f["sha256"]:
            cp_cmp["unchanged"].append(f["path"])
        else:
            cp_cmp["changed_later"].append(f["path"])
    import collections
    by_status = collections.Counter(f["git_status"] for f in files)
    cand_untracked = sorted(f for f in cand5 if st.get(f) == "??" or (f in tracked and st.get(f, "  ").strip()))
    commit_groups = {}
    for f in files:
        if f["git_status"] in ("untracked", "tracked_modified") and f["role"] in ("live code", "ui", "config", "test", "script", "evidence", "index manifest", "report", "task prompt", "build config"):
            commit_groups.setdefault(f["role"], []).append(f["path"])
    plan = {"status": "PLAN ONLY. Nothing was staged or committed by B7v. Needs separate explicit owner authorization.",
            "must_exclude": [".env.example (modified before this work; secrets-adjacent)", "Progress.md (owner has not authorized rewriting it; paste-ready entries live in the reports)",
                            "the 69 historical tracked deletions under prompts/ and project_plan/", "everything under artifacts/ (ignored; checkpoints/backups/logs/profiles)", "data/, *.duckdb, the LanceDB index",
                            "untracked files outside the BOM scope (images, .archify/, CLEANUP_ANALYSIS.md, etc.)"],
            "suggested_commits_in_order": [{"name": c, "count": len(v), "command_template": "git add -- <paths from commit_groups[" + c + "]>"} for c, v in sorted(commit_groups.items())],
            "commit_groups": {k: sorted(v) for k, v in sorted(commit_groups.items())},
            "tag_note": "A git tag/commit is a separate act. A versioned manifest/snapshot (this BOM + the B7u1a checkpoint + the B7u5 manifest) is NOT a Git release."}
    doc = {"task": "4.B7v", "kind": "candidate_bill_of_materials", "generated_utc": utc(), "generator": "scripts/build_group3_b7v_closure.py bom",
           "git": {"head": git("rev-parse", "HEAD").strip(), "branch": git("branch", "--show-current").strip(), "status_lines": len(st), "staged": git("diff", "--cached", "--name-only").splitlines(),
                   "note": "HEAD alone does NOT reproduce the candidate: most Group 3 work is untracked or modified in the working tree."},
           "environment": {"python": sys.version.split()[0], "packages": {k: md.version(k) for k in ("lancedb", "pyarrow", "fastapi", "starlette", "uvicorn", "duckdb", "pytest", "httpx", "websockets", "pydantic") if _has(k)}},
           "effective_defaults": effective_defaults(), "data_identities": data_identities(),
           "reconciliation": {"b7u5_manifest_file": "configs/group3_b7u5_audit_manifest.json", "b7u5_recorded_combined_sha256": man5["candidate"]["combined_sha256"], "b7u5_recomputed_from_manifest_entries": cand_digest,
                              "b7u5_manifest_self_consistent": cand_digest == man5["candidate"]["combined_sha256"], "b7u5_file_count": len(cand5), "b7u5_files_differing_from_working_tree": cand_diff,
                              "b7u5_candidate_unchanged": not cand_diff,
                              "b7u1a_checkpoint": {"files": len(cp["files"]), "snapshot_files_verified": cp_snapshot_ok, "manifest_sha256": sha(B7U1A), "live_unchanged": len(cp_cmp["unchanged"]),
                                                   "live_changed_in_later_tasks": len(cp_cmp["changed_later"]), "live_missing": cp_cmp["missing_live"],
                                                   "changed_later_paths": cp_cmp["changed_later"],
                                                   "explanation": "the checkpoint preserved the B7 candidate BEFORE B7u3-B7u5; files in changed_later_paths were legitimately edited by B7u3/B7u3a/B7u4/B7u4a (request boundary, workbench, focus fix). B7v changed no code."},
                              "documents_vs_code": "new B7v/B7u5 documents, scripts and results are NOT in the 62-file code freeze by design; they are listed in `files` with their own hashes."},
           "counts": {"files": len(files), "by_git_status": dict(by_status), "by_role": dict(collections.Counter(f["role"] for f in files))},
           "bom_combined_sha256": bom_digest, "bom_digest_algorithm": "sha256 over lines 'path<TAB>sha256' sorted by path, joined with LF, over `files`",
           "reconstruction_recipe": [
               "1. Do not touch the dirty working tree. Create an isolated clone: `git clone <repo> b7v_repro && cd b7v_repro && git checkout 62e23fb7796fdb0da30fcf645055686732532e38` (or `git worktree add` from an approved location).",
               "2. Overlay the BOM files that are not in HEAD (git_status untracked or tracked_modified) from the owner's retained working-tree snapshot or a path-specific commit made under separate authorization. After copying, verify every file: its SHA-256 must equal the BOM entry. No archive is provided here.",
               "3. Provide data the BOM deliberately excludes: `data/xbrl.duckdb` (read-only) and the LanceDB index at the path recorded in configs/phase_4_4_full_corpus_vector_index.json; verify index identity 158e6b06… and table version 56 with the B7u4a scripts.",
               "4. Create the Python environment with the package versions in `environment.packages`; run offline (HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONDONTWRITEBYTECODE=1).",
               "5. Verify: `python scripts/verify_group3_b7v_handoff.py` (BOM digest, B7u5 candidate digest, JSON/JSONL validity), then the commands in the independent-review handoff."],
           "commit_plan": plan, "files": files}
    BOM_OUT.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"files": len(files), "by_git_status": dict(by_status), "bom_sha": bom_digest[:16], "b7u5_unchanged": not cand_diff, "b7u5_self_consistent": doc["reconciliation"]["b7u5_manifest_self_consistent"],
                      "cp": doc["reconciliation"]["b7u1a_checkpoint"] | {"changed_later_paths": "…"}}, indent=1))


def _has(pkg) -> bool:
    try:
        md.version(pkg)
        return True
    except md.PackageNotFoundError:
        return False


HISTORICAL_GROUPS = {
    "test_anchored_filing_idioms_are_not_relative": "advisory period flags: 'most recent' inside an anchored filing idiom is over-flagged",
    "test_comparison_intent_is_flagged_even_when_the_second_party_is_unknown": "advisory comparison flag missed when the second party is unrecognized",
    "test_explicit_fiscal_year_label_variants_are_suggested_without_flags": "advisory FY label variants (fiscal yr., FY '99, ...) are flagged or not suggested",
    "test_guard_still_blocks_imperative_disregard_but_not_past_tense_description": "input-guard wording boundary for 'disregard'",
    "test_operative_override_phrasing_is_flagged_or_blocked": "operative override phrasings not flagged/blocked at the note stage",
    "test_ordinary_or_all_caps_words_never_suggest_one_word_registrants": "ordinary/all-caps words may still suggest one-word registrants as advisory candidates",
    "test_quoted_reported_or_legal_wording_is_not_flagged_as_override": "quoted/reported wording over-flagged as override",
    "test_recommendation_requests_are_refused_as_advice": "some recommendation phrasings are not refused as advice at the note stage",
    "test_relationships_and_temporal_comparisons_are_not_a_second_company": "relationship wording (auditor, lenders, directors) over-flagged as a second company",
    "test_relative_time_paraphrases_are_flagged": "some relative-time paraphrases ('two years back') are not flagged",
}


def parse_summary(lines: list[str]) -> dict:
    out = {"failed": None, "passed": None, "skipped": None, "deselected": 0}
    for l in lines:
        m = re.search(r"(\d+) failed", l)
        if m and "passed" in l:
            out["failed"] = int(m.group(1))
            out["passed"] = int(re.search(r"(\d+) passed", l).group(1))
            s = re.search(r"(\d+) skipped", l)
            out["skipped"] = int(s.group(1)) if s else 0
            d = re.search(r"(\d+) deselected", l)
            out["deselected"] = int(d.group(1)) if d else 0
    return out


def ids(text: str) -> list[str]:
    return sorted({re.sub(r" - .*$", "", l.strip()) for l in text.splitlines() if l.startswith("FAILED ")})


def build_disposition(a):
    full = Path(a.fresh_full).read_text(encoding="utf-8")
    summ_lines = Path(a.fresh_summary).read_text(encoding="utf-8").splitlines()
    fresh = ids(full)
    b4a = json.loads((ROOT / "results/group3_b7u4a_regression_manifest.json").read_text(encoding="utf-8"))["tests"]["final_failing_ids"]
    b5 = json.loads((ROOT / "results/group3_b7u5_preservation_and_regression.json").read_text(encoding="utf-8"))["tests"]["final_failing_ids"]
    counts = parse_summary(summ_lines)
    groups = {}
    for i in fresh:
        fn = re.sub(r"\[.*$", "", i.split("::")[1])
        groups.setdefault(fn, []).append(i)
    pat = re.compile(r"_source_diagnostics|source_advice|source_override|classify_period|comparison_reasons")
    reach_files = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "src").rglob("*.py") if "__pycache__" not in str(p) and pat.search(p.read_text(encoding="utf-8")))   # filesystem scan: untracked files count
    doc = {"task": "4.B7v", "kind": "regression_disposition", "generated_utc": utc(),
           "fresh_run": {"command": "python -m pytest tests -q -p no:cacheprovider -rfs   (HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONDONTWRITEBYTECODE=1)", "counts": counts, "doctor": [l for l in summ_lines if re.search(r"PASS|FAIL", l) and not l.startswith("FAILED")],
                         "skipped": [l for l in full.splitlines() if l.startswith("SKIPPED")], "failing_ids": fresh, "failing_id_count": len(fresh), "all_in_b7t_file": all(i.startswith("FAILED tests/test_b7t_proposal_policy.py") for i in fresh)},
           "baselines": {"b7u4a_final_failing_ids": len(b4a), "b7u5_final_failing_ids": len(b5)},
           "deltas": {"fresh_minus_b7u5": sorted(set(fresh) - set(b5)), "b7u5_minus_fresh": sorted(set(b5) - set(fresh)), "fresh_minus_b7u4a": sorted(set(fresh) - set(b4a)), "identical_to_b7u5": fresh == sorted(b5)},
           "historical_b7u5_counts_for_comparison": {"failed": 38, "passed": 5586, "skipped": 3, "label": "HISTORICAL (B7u5 final run), not this run"},
           "b7t_disposition": {"status": "UNRESOLVED HISTORICAL TESTS for the old proposal subsystem. Not passing, not fixed, not skipped, not xfailed, not irrelevant.",
                               "by_test_function": {fn: {"count": len(v), "what_it_concerns": HISTORICAL_GROUPS.get(fn, "(see test)")} for fn, v in sorted(groups.items())},
                               "source_still_reachable_from_live_flows": {"files_referencing_proposal_logic": reach_files,
                                                                          "how": "ContractEngine.prepare() runs _source_diagnostics() whenever a source_question note is supplied, in BOTH confirmed_scope_v1 and workbench_v1 (the UI sends the note). The workbench ignores the suggestions for prefill but still shows the flags. The legacy route does not use ContractEngine.",
                                                                          "claim": "this is NOT dead code"},
                               "technical_implication": "The note is never executable (every one of these tests also asserts /query/prepare from prose is never ready/digested and touches no backend; those assertions are not what fails). What fails is the QUALITY of advisory flags and suggestions and the note-stage advice/override refusal wording. Execution authority is unchanged: only a validated typed task + a server-minted single-use plan runs.",
                               "proposal": {"option_a_local_closure": "Option A's explicitly selected workflow does not depend on these semantic-proposer gates, so local Option A closure may be assessed separately from whole-repository all-green status.",
                                            "whole_repository": "NOT green: 38 failures remain and must be reported as such in every status.",
                                            "future_work": "Any future proposal, prefill or natural-language Q&A feature must carry these tests (or a prospectively reviewed replacement contract) as entry criteria.",
                                            "owner_decision_needed": "archival, retargeting, xfail or deletion of any of these tests requires explicit owner approval; B7v did none of it."}},
           "fresh_verification_this_task": {"focused_security_and_workbench_suites": json.loads(Path(a.focused).read_text()) if a.focused and Path(a.focused).exists() else "NOT RUN",
                                            "t1_matrix_rerun_no_mutants_no_real": _t1(a.t1), "real_app_authority_probes_rerun": _r02(a.r02), "t2_browser_rerun": _t2(a.t2)},
           "historical_not_rerun_this_task": ["R01 real-index binding matrix (13 server starts, ~13 min): last observed in B7u5 run, 13/13", "mutant battery (10/10 after harness revision 3): last observed in B7u5; B7v did not re-run it"]}
    DISP_OUT.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"fresh_counts": counts, "ids": len(fresh), "fresh_minus_b7u5": doc["deltas"]["fresh_minus_b7u5"], "identical_to_b7u5": doc["deltas"]["identical_to_b7u5"], "reach": reach_files}, indent=1))


def _t1(path):
    if not path or not Path(path).exists():
        return "NOT RUN"
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    s = d["summary"]
    return {"matrix_requests": s["matrix_requests"], "matrix_failed": s["matrix_failed"], "unauthorized_backend_calls": s["unauthorized_backend_calls"], "entrypoint_failed": s["entrypoint_failed"],
            "output_failed": s["output_failed"], "catalogue_failed": s["catalogue_failed"], "output_cases": len(d["output_policy_cases"]), "catalogue_checks": len(d["catalogue_and_corpus_checks"])}


def _r02(path):
    if not path or not Path(path).exists():
        return "NOT RUN"
    t = Path(path).read_text(encoding="utf-8")
    m = re.search(r'"probes": (\d+)', t)
    return {"probes": int(m.group(1)) if m else None, "all_pass": '"all_pass": true' in t, "unauthorized_probe_backend_calls_total": int(re.search(r'unauthorized_probe_backend_calls_total": (\d+)', t).group(1)) if "unauthorized_probe_backend_calls_total" in t else None}


def _t2(path):
    if not path or not Path(path).exists():
        return "NOT RUN"
    rows = [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]
    import collections
    return {"scenarios": len(rows), "verdicts": dict(collections.Counter(r["verdict"] for r in rows)), "browser": sorted({r["browser"] for r in rows}),
            "measured_widths": sorted({(r["requested_viewport"][0], r["viewport_measured"]["innerWidth"]) for r in rows}), "pass_with_unmeasured_width": [r["id"] for r in rows if r["verdict"] == "PASS" and r["viewport_measured"]["innerWidth"] != r["requested_viewport"][0]],
            "page_errors": sum(len(r.get("page_errors") or []) for r in rows)}


def build_gates():
    rows = [
        ("local_operator_experiments_with_fake_providers", "Local engineering closure", "CONDITIONAL GO", ["B7v verification (this task)", "B7u5 T0-T3 developer-side"], ["owner decisions listed in the handoff", "independent technical review recommended before relying on it"]),
        ("local_operator_use_beyond_experiments", "Operator use with real data", "NOT AUTHORIZED", [], ["independent technical review signed", "documented operator runbook (legacy exposure, 20/min session limit, single process)", "decision on dense-only CIK executability", "owner authorization"]),
        ("real_provider_invocation", "Paid/live provider", "NOT AUTHORIZED", [], ["explicit owner authorization and budget", "provider-specific privacy/retention review", "a bounded smoke with key handling reviewed", "answer-support review (below)"]),
        ("answer_quality_claims", "Claims about answer correctness or factual support", "NOT ESTABLISHED", [], ["real retrieval + real provider run on a custodian-held set", "independent human judgement of factual support per claim", "frozen metrics with cluster intervals"]),
        ("human_task_fidelity_claims", "Claims that users complete their intended tasks", "NOT ESTABLISHED", [], ["authorized 240-request pilot, then a blinded study, run by an independent custodian", "consent/retention terms", "named independent annotators and adjudicator", "independent review of the six schema additions"]),
        ("lan_public_network_release", "LAN / public / network deployment", "NO GO", [], ["authenticated ingress and tenancy model", "network threat review incl. DNS rebinding, proxies, multi-worker session/plan stores", "quotas and abuse controls", "independent security review", "separate explicit authorization"]),
        ("natural_language_parser_research_B7u6", "Optional parser comparison", "DEFERRED", [], ["approved independent natural data", "clearly justified gain over Option A", "owner approval of resources and licences"]),
        ("unrestricted_first_turn_qa", "Different product", "NOT PLANNED", [], ["separate capability, safety and evaluation contract; cannot be reached by relaxing the confirmed executor"]),
    ]
    doc = {"task": "4.B7v", "kind": "release_gate_matrix", "generated_utc": utc(), "verdict_vocabulary": ["GO", "CONDITIONAL GO", "NO GO", "NOT AUTHORIZED", "NOT ESTABLISHED", "DEFERRED", "NOT PLANNED"],
           "top_level_verdicts": {"local_engineering_closure": "CONDITIONAL GO", "independent_technical_and_human_product_evaluation": "NOT ESTABLISHED", "lan_public_network_release": "NO GO"},
           "signed_off_by": [], "sign_off_note": "No independent reviewer or custodian has signed anything. All signature slots are blank by design.",
           "gates": [{"id": r[0], "scope": r[1], "verdict": r[2], "evidence_present": r[3], "evidence_still_required": r[4]} for r in rows],
           "automatic_stop_conditions": ["any unauthorized backend call", "an unreviewed alias or identity promoted", "an old confirmation executable after New Chat", "an accepted tuple or filter that differs from the previewed one", "structured-to-dense fallback",
                                         "cross-scope or fabricated citation", "an unverifiable index identity shown as verified", "exposure beyond loopback", "a new portable failure ID"]}
    GATE_OUT.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("wrote", GATE_OUT.name, len(rows), "gates")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("bom")
    d = sub.add_parser("disposition")
    for k in ("fresh_full", "fresh_summary", "focused", "t1", "t2", "r02"):
        d.add_argument("--" + k.replace("_", "-"), dest=k, default=None)
    sub.add_parser("gates")
    a = ap.parse_args()
    {"bom": lambda: build_bom(), "disposition": lambda: build_disposition(a), "gates": lambda: build_gates()}[a.cmd]()


if __name__ == "__main__":
    main()
