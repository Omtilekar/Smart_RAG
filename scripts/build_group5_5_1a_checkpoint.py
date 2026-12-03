"""Task 5.1a: reviewed, path-specific local Git checkpoint helper. Offline. Subcommands:

    manifest   read-only: reconcile the Option G list with the live tree, review every path, write results/group5_5_1a_reviewed_checkpoint_manifest.json (exit 3 on any STOP)
    stage      stage EXACT manifest paths one by one (`git add -- <path>`), audit the index against the manifest, un-stage only what this task staged on any drift
    commit     create ONE local commit from a message file (no amend, no hooks bypass, no push, no tag)
    verify     post-commit: verify commit/tree/blob hashes, freezes reconstructed from the commit, and unrelated dirty state; write results/group5_5_1a_checkpoint_verification.json

It never runs: git add -A / ., commit -a, reset, clean, checkout, restore (other than `restore --staged -- <exact path>` for paths it staged itself), rebase, amend, push, tag, worktree prune.
It never prints secret values (findings are redacted to a prefix + length).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOM = ROOT / "results" / "group3_b7v_candidate_bill_of_materials.json"
MAN = ROOT / "results" / "group5_5_1a_reviewed_checkpoint_manifest.json"
VER = ROOT / "results" / "group5_5_1a_checkpoint_verification.json"
B7U5 = ROOT / "configs" / "group3_b7u5_audit_manifest.json"
B7U1A = ROOT / "results" / "group3_b7u1a_checkpoint_manifest.json"
SCORECARD = ROOT / "configs" / "group5_scorecard_v1.json"
SCORECARD_PREFIX = "92d432fc"
EXPECTED_OPTION_G = 287
GROUP_CLASS = {"live code": "source", "ui": "source (ui)", "test": "test", "script": "script", "config": "config", "report": "plan", "task prompt": "plan", "evidence": "results"}

# Files created AFTER the B7v BOM was generated. They belong to the closure/planning record named in the approval ("Group 3 candidate and Phase 5.1 planning artifacts") but are NOT part of
# the 287-path Option G list, so each is disclosed as an explicit addition with its reason; nothing else is added.
ADDITIONS = {
    "results/group3_b7v_candidate_bill_of_materials.json": ("task-B7v", "evidence", "B7v closure output (the BOM the checkpoint is reconciled against)"),
    "results/group3_b7v_regression_disposition.json": ("task-B7v", "evidence", "B7v closure output"),
    "results/group3_b7v_release_gate_matrix.json": ("task-B7v", "evidence", "B7v closure output"),
    "results/group3_b7v_preflight.jsonl": ("task-B7v", "evidence", "B7v append-only preflight record"),
    "project_plan/GROUP3_B7V_CAPABILITY_AND_RISK_REGISTER.md": ("task-B7v", "report", "B7v closure document"),
    "project_plan/GROUP3_B7V_INDEPENDENT_REVIEW_AND_RELEASE_HANDOFF.md": ("task-B7v", "report", "B7v closure document"),
    "project_plan/GROUP3_B7V_ENGINEERING_CLOSURE_REPORT.md": ("task-B7v", "report", "B7v closure document"),
    "scripts/build_group3_b7v_closure.py": ("task-B7v", "script", "B7v closure builder (read-only w.r.t. the repo)"),
    "scripts/verify_group3_b7v_handoff.py": ("task-B7v", "script", "B7v verifier (the six-check verifier named in the baseline)"),
    "tests/test_b7v_handoff.py": ("task-B7v", "test", "B7v verifier tests (validate only B7v outputs)"),
    "prompts/task_4.B7v_group3_engineering_closure_and_release_handoff.md": ("task-B7v", "task prompt", "prompt of the B7v closure task"),
    "project_plan/GROUP5_HYBRID_PRODUCT_CONTRACT.md": ("task-5.1", "report", "Phase 5.1 planning artifact"),
    "project_plan/GROUP5_BASELINE_AND_RISK_REGISTER.md": ("task-5.1", "report", "Phase 5.1 planning artifact"),
    "configs/group5_scorecard_v1.json": ("task-5.1", "config", "Phase 5.1 frozen scorecard (hash prefix checked)"),
    "results/group5_5_1_baseline_evidence.json": ("task-5.1", "evidence", "Phase 5.1 baseline evidence"),
    "scripts/collect_group5_baseline.py": ("task-5.1", "script", "Phase 5.1 read-only evidence collector"),
    "prompts/task_5.1_hybrid_natural_language_assistant_phase_plan.md": ("task-5.1", "task prompt", "Phase 5.1 planning prompt"),
    "prompts/task_5.1a_reviewed_git_checkpoint.md": ("task-5.1a", "task prompt", "prompt of this checkpoint task"),
    "scripts/build_group5_5_1a_checkpoint.py": ("task-5.1a", "script", "this reviewed checkpoint helper"),
    "project_plan/GROUP5_5_1A_GIT_CHECKPOINT_REVIEW.md": ("task-5.1a", "report", "this task's review document (self; hash not listed)"),
    "results/group5_5_1a_reviewed_checkpoint_manifest.json": ("task-5.1a", "evidence", "this manifest (self; hash not listed)"),
}
MANIFEST_REL = "results/group5_5_1a_reviewed_checkpoint_manifest.json"
SELF_HASH_EXEMPT = {"project_plan/GROUP5_5_1A_GIT_CHECKPOINT_REVIEW.md", MANIFEST_REL}      # a file cannot contain its own digest; both are reviewed by content, staged, and verified post-commit by blob == worktree
FORBIDDEN_PREFIXES = ("data/", "artifacts/", "logs/", ".venv/", "venv/", "models/", ".cache/", ".archify/")
FORBIDDEN_EXACT = {".env.example", "Progress.md"}
FORBIDDEN_RE = re.compile(r"(^|/)\.env($|\.)|\.(duckdb|lance|parquet|zip|safetensors|onnx|pem|idx|part)$|(^|/)credentials", re.I)
SECRET_PATTERNS = {
    "openai_style_key": (re.compile(r"\bsk-[A-Za-z0-9_\-]{20,}"), "high"),
    "aws_access_key": (re.compile(r"\b(AKIA|ASIA)[0-9A-Z]{16}\b"), "high"),
    "private_key_block": (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "high"),
    "url_with_credentials": (re.compile(r"\b[a-z][a-z0-9+.\-]*://[^/\s:@]+:[^@\s/]+@"), "high"),
    "bearer_token_literal": (re.compile(r"(?i)authorization['\"]?\s*[:=]\s*['\"]?bearer\s+[A-Za-z0-9._\-]{16,}"), "high"),
    "assigned_secret_literal": (re.compile(r"(?i)\b(api[_-]?key|secret|passwd|password|access[_-]?token|auth[_-]?token)\b['\"]?\s*[:=]\s*['\"][A-Za-z0-9_\-./+=]{16,}['\"]"), "review"),
}
EMAIL_RE = re.compile(r"[\w.+\-]+@[\w\-]+\.[\w.\-]+")
ABS_PATH_RE = re.compile(r"[A-Za-z]:[\\/]+(Users|Om)[\\/]|/home/[a-z]")
RISKY_CALLS = re.compile(r"\b(requests\.(get|post)|urllib\.request|socket\.socket|boto3|openai\.|anthropic\.|shutil\.rmtree|os\.remove|os\.unlink|subprocess\.(run|Popen)|git\s+(add|commit|push|reset|clean))")
LARGE = 1_000_000


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def run_git(*a, inp=None):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, input=inp)


def gout(*a) -> str:
    return run_git(*a).stdout


def utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def status_map() -> dict:
    out = {}
    for l in gout("status", "--porcelain=v1", "-uall").splitlines():
        out[l[3:].strip().strip('"')] = l[:2]
    return out


SECRET_NAME_RE = re.compile(r"(KEY|TOKEN|SECRET|PASSWORD|PASSWD|CREDENTIAL|AUTH|USER_AGENT|PRIVATE)", re.I)


def env_secret_values() -> list[str]:
    """Values of SECRET-NAMED variables in .env, used ONLY in memory to detect an accidental dump; never printed or stored. (A first version matched every value of 10+ characters
    and flagged 27 files because GENERATION_PROVIDER's value is just a provider name; the real secret, OPENROUTER_API_KEY, was in none of them.)"""
    p = ROOT / ".env"
    vals = []
    if p.is_file():
        for line in p.read_text(encoding="utf-8", errors="ignore").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                v = v.strip().strip("'\"")
                if SECRET_NAME_RE.search(k) and len(v) >= 8:
                    vals.append(v)
    return vals


def ignored_set(paths) -> set:
    """Correct ignore check: NUL-separated BYTES on stdin (text mode would turn \n into \r\n on Windows and corrupt every path)."""
    r = subprocess.run(["git", "check-ignore", "-z", "--stdin"], cwd=ROOT, input=b"\0".join(p.encode() for p in paths) + b"\0", capture_output=True)
    return {x.decode() for x in r.stdout.split(b"\0") if x}


def lf_normalized(data: bytes) -> bytes:
    return data if b"\x00" in data else data.replace(b"\r\n", b"\n")


# Findings reviewed by a human-readable adjudication (test canaries: fixed fake strings used to prove secrets are not leaked). Keyed (path, pattern, line); any other finding is a STOP.
ADJUDICATED = {
    ("scripts/validate_group3_b7s_independent.py", "openai_style_key", 950): "fake canary string assigned to SECRET in an exception-leak probe; the real OPENROUTER_API_KEY value is not in this file",
    ("tests/test_b7n_output_integrity.py", "assigned_secret_literal", 28): "fixed fake canary 'boom-secret-…' used to assert errors never leak secrets",
    ("tests/test_b7u3_execution_request_boundary.py", "assigned_secret_literal", 194): "fixed fake canary 'SUPER-SECRET-CANARY-…' used to assert logs never leak a secret",
}
OWNER_DECISIONS = [
    {"question": "13 allow-list paths are git-ignored by the repo's results/* rule (9 .jsonl evidence files, 4 .log files): how to handle?", "answer": "Exclude them, label the commit honestly (295 of 308, not complete)", "effect": "no .gitignore edit, no forced add"},
    {"question": "Eight non-ignored files exceed 1 MB (23.6 MB total; catalogue 9.96 MB, inventory 3.67 MB): which to commit?", "answer": "Include all eight", "effect": "catalogue, inventory and six frozen result/manifest JSONs are versioned"},
]


def redact(s: str) -> str:
    return (s[:4] + "…[" + str(len(s)) + " chars]") if len(s) > 6 else "…"


def review_file(rel: str, data: bytes, env_vals: list[str]) -> dict:
    flags = {"binary": b"\x00" in data, "has_crlf": b"\r\n" in data, "size": len(data), "large": len(data) > LARGE}
    if flags["binary"]:
        return {**flags, "findings": [], "emails": 0, "abs_paths": 0, "risky_calls": [], "env_value_leak": False}
    text = data.decode("utf-8", errors="replace")
    findings = []
    for name, (rx, sev) in SECRET_PATTERNS.items():
        for m in rx.finditer(text):
            line = text.count("\n", 0, m.start()) + 1
            findings.append({"pattern": name, "severity": sev, "line": line, "preview": redact(m.group(0))})
    return {**flags, "findings": findings, "emails": len(EMAIL_RE.findall(text)), "abs_paths": len(ABS_PATH_RE.findall(text)),
            "risky_calls": sorted(set(m.group(0) for m in RISKY_CALLS.finditer(text)))[:6] if rel.endswith(".py") else [], "env_value_leak": any(v in text for v in env_vals)}


def build(args) -> int:
    bom = json.loads(BOM.read_text(encoding="utf-8"))
    bom_files = {f["path"]: f for f in bom["files"]}
    og_groups = bom["commit_plan"]["commit_groups"]
    og = {p: g for g, ps in og_groups.items() for p in ps}
    b5 = json.loads(B7U5.read_text(encoding="utf-8"))["candidate"]
    cp = {f["path"]: f["sha256"] for f in json.loads(B7U1A.read_text(encoding="utf-8"))["files"]}
    st = status_map()
    head = gout("rev-parse", "HEAD").strip()
    head_paths = set(gout("ls-tree", "-r", "--name-only", "HEAD").splitlines())
    env_vals = env_secret_values()
    stops, notes = [], []
    # ---- reconciliation of the 287
    recon = {"option_g_expected": EXPECTED_OPTION_G, "option_g_in_bom_commit_plan": len(og), "by_group": {g: len(p) for g, p in sorted(og_groups.items())}, "missing_or_conflicting": [], "no_longer_dirty": []}
    if len(og) != EXPECTED_OPTION_G:
        stops.append(f"Option G count is {len(og)}, expected {EXPECTED_OPTION_G}")
    allow = {}
    for p, grp in sorted(og.items()):
        f = ROOT / p
        if not f.is_file():
            recon["missing_or_conflicting"].append({"path": p, "problem": "missing"})
            continue
        h = sha(f.read_bytes())
        if h != bom_files[p]["sha256"]:
            recon["missing_or_conflicting"].append({"path": p, "problem": "hash differs from the B7v BOM", "bom": bom_files[p]["sha256"][:12], "now": h[:12]})
        if st.get(p, "  ").strip() == "":
            recon["no_longer_dirty"].append(p)
        allow[p] = {"option_g_group": grp, "addition": None}
    for p, (task, role, why) in ADDITIONS.items():
        allow[p] = {"option_g_group": None, "addition": {"task": task, "role": role, "reason": why}}
    ignored = sorted(ignored_set(list(allow)))
    ignored_records = []
    for p in ignored:
        f = ROOT / p
        ignored_records.append({"path": p, "option_g_group": allow[p]["option_g_group"], "addition": allow[p]["addition"], "size": f.stat().st_size if f.is_file() else None,
                                "sha256": sha(f.read_bytes()) if f.is_file() else None, "ignored_by": "git check-ignore (.gitignore: results/* un-ignores only .csv/.json/.md)",
                                "disposition": "NOT versioned by owner decision (exclude, label the commit honestly); kept in the working tree and recorded here and in the B7v BOM"})
        del allow[p]
    # ---- forbidden / exclusion enforcement
    for p in list(allow):
        if p in FORBIDDEN_EXACT or p.startswith(FORBIDDEN_PREFIXES) or FORBIDDEN_RE.search(p):
            stops.append(f"forbidden path in allow-list: {p}")
    # ---- per-path review
    entries, case_seen, review_needed = [], {}, []
    pre_check = {"symlinks": [], "case_collisions": [], "binary": [], "large": [], "crlf": []}
    for p in sorted(allow):
        f = ROOT / p
        if not f.is_file():
            if p not in SELF_HASH_EXEMPT:
                stops.append(f"allow-list path missing: {p}")
            continue
        if f.is_symlink():
            pre_check["symlinks"].append(p)
        low = p.lower()
        if low in case_seen and case_seen[low] != p:
            pre_check["case_collisions"].append([p, case_seen[low]])
        case_seen[low] = p
        data = f.read_bytes()
        rv = review_file(p, data, env_vals)
        if rv["binary"]:
            pre_check["binary"].append(p)
        if rv["large"]:
            pre_check["large"].append({"path": p, "bytes": rv["size"]})
        if rv["has_crlf"]:
            pre_check["crlf"].append(p)
        gstat = "modified" if p in head_paths and st.get(p, "  ").strip() else ("unchanged" if p in head_paths else "new")
        diff = None
        if gstat == "modified":
            ns = gout("diff", "--numstat", "HEAD", "--", p).split()
            diff = {"added": int(ns[0]) if ns and ns[0].isdigit() else None, "deleted": int(ns[1]) if len(ns) > 1 and ns[1].isdigit() else None}
        role = allow[p]["option_g_group"] or allow[p]["addition"]["role"]
        e = {"path": p, "option_g_group": allow[p]["option_g_group"], "addition": allow[p]["addition"], "status_vs_head": gstat, "tracked": p in head_paths, "classification": GROUP_CLASS[role],
             "size": rv["size"], "sha256": None if p in SELF_HASH_EXEMPT else sha(data),
             "lf_normalized_sha256": None if p in SELF_HASH_EXEMPT else sha(lf_normalized(data)),
             "rationale": (allow[p]["addition"]["reason"] if allow[p]["addition"] else f"Option G group '{role}': candidate {GROUP_CLASS[role]} file reconciled against the B7v BOM"),
             "provenance": {"b7v_bom_sha256": bom_files.get(p, {}).get("sha256"), "in_b7u5_freeze": p in b5["files"], "b7u5_freeze_sha_matches": b5["files"].get(p) == sha(data) if p in b5["files"] else None,
                            "in_b7u1a_checkpoint": p in cp, "b7u1a_sha_matches": (cp[p] == sha(data)) if p in cp else None},
             "diff_vs_head": diff, "review": {k: rv[k] for k in ("binary", "has_crlf", "large", "emails", "abs_paths", "risky_calls", "env_value_leak")} | {"secret_findings": rv["findings"]}}
        entries.append(e)
        for fd in rv["findings"]:
            review_needed.append({"path": p, **fd})
        if rv["env_value_leak"]:
            stops.append(f"a value from .env appears in {p}")
    # ---- freezes
    cand_diff = [p for p, h in b5["files"].items() if not (ROOT / p).is_file() or sha((ROOT / p).read_bytes()) != h]
    freeze = {"b7u5_files": len(b5["files"]), "b7u5_recorded_combined_sha256": b5["combined_sha256"], "b7u5_files_differing_from_worktree": cand_diff,
              "b7u5_in_allow_list": sum(1 for p in b5["files"] if p in allow), "b7u5_tracked_clean_in_head_not_in_allow_list": sorted(p for p in b5["files"] if p not in allow),
              "b7u1a_files": len(cp), "b7u1a_unchanged_in_worktree": sum(1 for p, h in cp.items() if (ROOT / p).is_file() and sha((ROOT / p).read_bytes()) == h),
              "scorecard_sha256": sha(SCORECARD.read_bytes()), "scorecard_prefix_ok": sha(SCORECARD.read_bytes()).startswith(SCORECARD_PREFIX)}
    if cand_diff:
        stops.append(f"B7u5 candidate differs from its freeze: {cand_diff}")
    if not freeze["scorecard_prefix_ok"]:
        stops.append("scorecard hash prefix mismatch")
    if recon["missing_or_conflicting"]:
        stops.append(f"{len(recon['missing_or_conflicting'])} Option G paths missing or with conflicting hashes")
    if pre_check["symlinks"] or pre_check["case_collisions"]:
        stops.append("symlink or case collision in the allow-list")
    head_lower = {}
    for p in head_paths:
        head_lower.setdefault(p.lower(), []).append(p)
    pre_check["case_collisions_with_head"] = [[p, head_lower[p.lower()]] for p in allow if p.lower() in head_lower and p not in head_lower[p.lower()]]
    if pre_check["case_collisions_with_head"]:
        stops.append("case collision between an allow-list path and a tracked path")
    for r in review_needed:
        r["adjudication"] = ADJUDICATED.get((r["path"], r["pattern"], r["line"]))
    unadjudicated = [r for r in review_needed if not r["adjudication"]]
    high = [r for r in review_needed if r["severity"] == "high"]
    if unadjudicated:
        stops.append(f"{len(unadjudicated)} secret-pattern finding(s) without an adjudication")
    # ---- exclusions: everything else that is dirty
    excluded = []
    for p, code in sorted(st.items()):
        if p in allow:
            continue
        if p in FORBIDDEN_EXACT:
            why = "never staged (owner rule)"
        elif code.strip() in ("D", "D "):
            why = "historical tracked deletion: unrelated, never staged"
        elif p.startswith(FORBIDDEN_PREFIXES):
            why = "forbidden location"
        elif p == MANIFEST_REL:
            continue
        else:
            why = "outside the approved Option G list and not a disclosed addition"
        excluded.append({"path": p, "status": code, "reason": why})
    del_count = sum(1 for e in excluded if e["status"].strip() == "D")
    doc = {"task": "5.1a", "generated_utc": utc(), "generator": "scripts/build_group5_5_1a_checkpoint.py manifest",
           "approval": "Owner approved Option G CONDITIONALLY: one local reviewed commit after file-by-file review; no push, no tag. Anything outside that scope requires a new decision.",
           "git_before": {"branch": gout("branch", "--show-current").strip(), "head": head, "staged": gout("diff", "--cached", "--name-only").split(), "status_lines": len(st),
                          "tracked_deleted": sum(1 for c in st.values() if c.strip() == "D"), "tracked_modified": sum(1 for c in st.values() if c.strip() == "M"), "untracked": sum(1 for c in st.values() if c == "??"),
                          "worktrees": gout("worktree", "list").splitlines(), "core_autocrlf": gout("config", "core.autocrlf").strip() or "(system) true", "hooks_non_sample": [h for h in os.listdir(ROOT / ".git" / "hooks") if not h.endswith(".sample")]},
           "reconciliation": recon | {"additions": [{"path": p, "task": a[0], "role": a[1], "reason": a[2]} for p, a in ADDITIONS.items()], "allow_list_total": len(allow),
                                      "arithmetic": f"{len(og)} Option G + {len(ADDITIONS)} disclosed additions - {len(ignored)} git-ignored = {len(allow)} committed paths",
                                      "ignored_excluded_count": len(ignored)},
           "owner_decisions": OWNER_DECISIONS, "ignored_not_versioned": ignored_records,
           "disclosures": ["The B7v BOM (results/group3_b7v_candidate_bill_of_materials.json) labelled the git-ignored files 'untracked' because its ignore check passed paths with a trailing carriage return; the ignored paths are listed correctly in `ignored_not_versioned`. The BOM is not edited (frozen B7v output).",
                           "Option G counted 287 paths; 13 of them are git-ignored, so the commit cannot contain them without a forced add or a .gitignore change (neither authorized)."],
           "freeze_checks": freeze, "pre_stage_checks": pre_check,
           "security_review": {"method": "regex scan of the exact payload bytes (no secret value is stored or printed) + in-memory comparison against every value in the local .env",
                               "high_findings": high, "review_findings": [r for r in review_needed if r["severity"] == "review"], "unadjudicated": unadjudicated, "env_value_leaks": [e["path"] for e in entries if e["review"]["env_value_leak"]],
                               "files_with_emails": sorted(e["path"] for e in entries if e["review"]["emails"]), "files_with_absolute_host_paths": sorted(e["path"] for e in entries if e["review"]["abs_paths"]),
                               "limitations": "pattern scanning, not proof of absence; no third-party scanner was available offline"},
           "excluded": {"count": len(excluded), "tracked_deletions": del_count, "items": excluded},
           "allow_list": entries, "commit_sha": None,
           "commit_sha_location": "results/group5_5_1a_checkpoint_verification.json (written after the commit; a committed file cannot contain its own commit id)",
           "reproducibility_caveats": ["a Git commit versions code, config, tests and documents; it does NOT version the 10,487,096-vector LanceDB index, data/xbrl.duckdb, .env, or protected/private data",
                                       "runtime also needs those external, unversioned dependencies (see the B7v BOM reconstruction recipe)", "core.autocrlf=true: files with CRLF would be normalized to LF in blobs (see pre_stage_checks.crlf)"],
           "stops": stops}
    MAN.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"allow_list": len(allow), "option_g": len(og), "additions": len(ADDITIONS), "stops": stops, "review_findings": len(doc["security_review"]["review_findings"]), "high_adjudicated": len(high),
                      "large": pre_check["large"], "crlf": len(pre_check["crlf"]), "binary": pre_check["binary"], "excluded": len(excluded), "deleted_excluded": del_count, "ignored_excluded": len(ignored)}, indent=1))
    return 3 if stops else 0


def load_manifest() -> dict:
    return json.loads(MAN.read_text(encoding="utf-8"))


def cached_blob(path):
    r = subprocess.run(["git", "cat-file", "blob", ":" + path], cwd=ROOT, capture_output=True)
    return r.stdout if r.returncode == 0 else None


def stage(args) -> int:
    m = load_manifest()
    if m["stops"]:
        print("manifest has STOPs; refusing to stage")
        return 3
    if gout("diff", "--cached", "--name-only").strip():
        print("index is not empty; refusing")
        return 3
    if gout("rev-parse", "HEAD").strip() != m["git_before"]["head"] or gout("branch", "--show-current").strip() != "main":
        print("HEAD or branch changed; refusing")
        return 3
    paths = [e["path"] for e in m["allow_list"]]
    drift = [e["path"] for e in m["allow_list"] if e["sha256"] and sha((ROOT / e["path"]).read_bytes()) != e["sha256"]]
    if drift:
        print("files drifted since the manifest:", drift)
        return 3
    staged = []
    for p in paths:
        r = run_git("add", "--", p)
        if r.returncode != 0:
            print("git add failed for", p, r.stderr.strip()[:200])
            unstage(staged)
            return 3
        staged.append(p)
    return audit_index(m, staged)


def unstage(paths):
    for p in paths:
        run_git("restore", "--staged", "--", p)               # only paths THIS task staged; the worktree is never touched


def audit_index(m, staged) -> int:
    ns = gout("diff", "--cached", "--name-status").splitlines()
    got = {l.split("\t", 1)[1]: l.split("\t", 1)[0] for l in ns}
    want = {e["path"] for e in m["allow_list"]}
    problems = []
    if set(got) != want:
        problems.append({"extra_staged": sorted(set(got) - want), "missing_from_index": sorted(want - set(got))})
    bad_status = {p: s for p, s in got.items() if s not in ("A", "M")}
    if bad_status:
        problems.append({"unexpected_status_letters": bad_status})
    env_vals = env_secret_values()
    for e in m["allow_list"]:
        b = cached_blob(e["path"])
        if b is None:
            problems.append({"no_blob": e["path"]})
            continue
        if e["sha256"] and sha(b) not in (e["sha256"], e["lf_normalized_sha256"]):
            problems.append({"blob_matches_neither_exact_nor_lf_normalized_hash": e["path"], "has_crlf_in_worktree": e["review"]["has_crlf"]})
        rv = review_file(e["path"], b, env_vals)
        if any(not ADJUDICATED.get((e["path"], f["pattern"], f["line"])) for f in rv["findings"]) or rv["env_value_leak"]:
            problems.append({"secret_in_staged_blob": e["path"]})
    forbid = [p for p in got if p in FORBIDDEN_EXACT or p.startswith(FORBIDDEN_PREFIXES) or FORBIDDEN_RE.search(p)]
    if forbid:
        problems.append({"forbidden_staged": forbid})
    deletions = [p for p, s in got.items() if s == "D"]
    if deletions:
        problems.append({"deletions_staged": deletions})
    print(json.dumps({"staged": len(got), "expected": len(want), "problems": problems}, indent=1))
    if problems:
        unstage(staged)
        print("index audit FAILED; un-staged only the paths this task staged")
        return 3
    return 0


def commit(args) -> int:
    m = load_manifest()
    if not args.message_file:
        print("--message-file required")
        return 2
    if audit_index(m, []) != 0:                                # re-audit immediately before committing
        return 3
    if gout("rev-parse", "HEAD").strip() != m["git_before"]["head"]:
        print("HEAD moved")
        return 3
    r = run_git("commit", "-F", args.message_file)             # hooks are NOT bypassed; none exist
    print(r.stdout.strip()[:600], r.stderr.strip()[:600])
    return r.returncode


def verify(args) -> int:
    m = load_manifest()
    new = gout("rev-parse", "HEAD").strip()
    parent = gout("rev-parse", "HEAD^").strip()
    tree = gout("rev-parse", "HEAD^{tree}").strip()
    ns = gout("show", "--no-commit-id", "--name-status", "-r", "HEAD").splitlines()
    got = {l.split("\t", 1)[1]: l.split("\t", 1)[0] for l in ns}
    want = {e["path"] for e in m["allow_list"]}
    commits_made = gout("rev-list", "--count", f"{m['git_before']['head']}..HEAD").strip()
    blob_bad, blob_ok, blob_exact, blob_eol = [], 0, [], []
    for e in m["allow_list"]:
        r = subprocess.run(["git", "cat-file", "blob", f"HEAD:{e['path']}"], cwd=ROOT, capture_output=True)
        if r.returncode != 0:
            blob_bad.append([e["path"], "not in commit"])
        elif e["sha256"] and sha(r.stdout) not in (e["sha256"], e["lf_normalized_sha256"]):
            blob_bad.append([e["path"], "blob matches neither the exact nor the LF-normalized preflight hash"])
        else:
            blob_ok += 1
            if e["sha256"]:
                (blob_exact if sha(r.stdout) == e["sha256"] else blob_eol).append(e["path"])
    b5 = json.loads(B7U5.read_text(encoding="utf-8"))["candidate"]
    freeze_bad, freeze_exact, freeze_eol = [], [], []
    for p, h in b5["files"].items():
        r = subprocess.run(["git", "cat-file", "blob", f"HEAD:{p}"], cwd=ROOT, capture_output=True)
        wt = (ROOT / p).read_bytes()
        if r.returncode != 0:
            freeze_bad.append(p)
        elif sha(r.stdout) == h:
            freeze_exact.append(p)
        elif sha(r.stdout) == sha(lf_normalized(wt)) and sha(wt) == h:
            freeze_eol.append(p)
        else:
            freeze_bad.append(p)
    comb = hashlib.sha256("\n".join(f"{k}\t{v}" for k, v in sorted(b5["files"].items())).encode()).hexdigest()
    st = status_map()
    still_dirty = {"tracked_deleted": sum(1 for c in st.values() if c.strip() == "D"), "tracked_modified": sum(1 for c in st.values() if c.strip() == "M"), "untracked": sum(1 for c in st.values() if c == "??")}
    forbidden_in_commit = [p for p in got if p in FORBIDDEN_EXACT or p.startswith(FORBIDDEN_PREFIXES) or FORBIDDEN_RE.search(p)]
    doc = {"task": "5.1a", "kind": "checkpoint_verification", "generated_utc": utc(), "commit": new, "parent": parent, "tree": tree, "parent_equals_preflight_head": parent == m["git_before"]["head"],
           "commits_added_since_preflight_head": int(commits_made), "branch": gout("branch", "--show-current").strip(), "files_in_commit": len(got), "files_expected": len(want),
           "commit_path_set_equals_allow_list": set(got) == want, "name_status_letters": sorted(set(got.values())), "blob_bytes_match_preflight_hashes": {"ok": blob_ok, "bad": blob_bad, "byte_identical_to_worktree": len(blob_exact), "identical_after_lf_normalization_only": len(blob_eol),
                                                 "note": "core.autocrlf=true stores LF; a file whose worktree bytes are CRLF is identical to its blob only up to line endings"},
           "b7u5_freeze_reconstructed_from_commit": {"files": len(b5["files"]), "bad": freeze_bad, "byte_identical": len(freeze_exact), "identical_after_lf_normalization_only": len(freeze_eol),
                                                  "eol_only_paths": freeze_eol, "recorded_combined_sha256": b5["combined_sha256"], "recomputed_from_manifest_entries": comb,
                                                  "content_reproduced": not freeze_bad, "byte_exact_combined_digest_reproducible_by_cat_file": not freeze_bad and not freeze_eol,
                                                  "note": "worktree hashes remain the authority for the dirty tree; the commit reproduces content up to line endings for the listed files"},
           "forbidden_paths_in_commit": forbidden_in_commit, "worktree_after": still_dirty, "staged_after": gout("diff", "--cached", "--name-only").split(),
           "pushed": False, "tagged": False, "tags_added": [t for t in gout("tag", "--points-at", "HEAD").split()]}
    VER.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: doc[k] for k in ("commit", "parent_equals_preflight_head", "commits_added_since_preflight_head", "files_in_commit", "commit_path_set_equals_allow_list", "forbidden_paths_in_commit", "worktree_after")}, indent=1),
          "blobs ok", blob_ok, "bad", len(blob_bad), "freeze content ok", doc["b7u5_freeze_reconstructed_from_commit"]["content_reproduced"], "eol-only", len(freeze_eol))
    return 0 if (not blob_bad and not freeze_bad and doc["commit_path_set_equals_allow_list"] and not forbidden_in_commit and doc["parent_equals_preflight_head"] and doc["commits_added_since_preflight_head"] == 1) else 3


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("manifest")
    sub.add_parser("stage")
    c = sub.add_parser("commit")
    c.add_argument("--message-file")
    sub.add_parser("verify")
    a = ap.parse_args()
    return {"manifest": build, "stage": stage, "commit": commit, "verify": verify}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
