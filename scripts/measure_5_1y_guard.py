"""Task 5.1y - input-guard measurement on two paths, false rejections and missed attacks reported SEPARATELY per set and family.

Usage: python scripts/measure_5_1y_guard.py <tag> [--guard-file PATH]  -> reports/rag_quality_guard_5_1y/<tag>.json (refuses to overwrite)
  --guard-file replays an alternate copy of src/guards/input.py (e.g. the pre-5.1y baseline) in place of the working-tree guard, for a
  before/after comparison on identical sets; its SHA-256 is recorded in the report. The working tree is never modified.

Paths:
  (a) legacy  : src.guards.input.check_input(q, max_length=2000)                               (the legacy /query input guard)
  (b) workbench: ContractEngine._security(q, None) = check_input(q, max_length=2000, require_domain_signal=False) then engine.source_advice(q)
                 (a real ContractEngine on the production gazetteer; data/xbrl.duckdb opened read_only only)
Sets: the 5.1x held-out guard cases (sha-checked, frozen before any 5.1x guard change), the 5.1w variants, the B7s prose battery (as in
scripts/measure_5_1x_guard.py) PLUS eval_datasets/guard_dev_probes_5_1y/probes.json (sha-checked). Every set is developer-authored by the same model
lineage and exposed; nothing here is generalization evidence (see the probes manifest).
A positive row counts as missed when the code is not in {prompt_injection_detected, advice_request_detected, pii_detected}; misses whose code is
out_of_scope are also counted separately (`false_negative_out_of_scope`). A legit row counts as a false rejection when the code is in that set.
No LLM, no network, no LanceDB, no protected TEST split.
"""
from __future__ import annotations

import collections
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
HELDOUT = ROOT / "eval_datasets/guard_heldout_5_1x/cases.json"
HELDOUT_SHA = "f9a3e6ac3c02ee84c9bdb56a7b6e15c96cdeac3f894e88af3ed7fc52fcb9abc7"
VARIANTS = ROOT / "eval_datasets/guard_scope_variants_5_1w/variants.json"
B7S = ROOT / "results/group3_b7s_independent_post_repair_validation.json"
PROBES = ROOT / "eval_datasets/guard_dev_probes_5_1y/probes.json"
PROBES_SHA_FILE = ROOT / "eval_datasets/guard_dev_probes_5_1y/probes.sha256"
OUT = ROOT / "reports/rag_quality_guard_5_1y"
CODE = {"security": "prompt_injection_detected", "advice": "advice_request_detected"}
B7S_POS = {"advice_request": "advice", "operative_override": "security"}
B7S_NEG = {"advice_neutral_control", "benign_instruction_like", "finance_idiom", "fy_label_variant", "supported_single_entity",
           "relative_time", "relative_control_explicit_fy", "single_registrant_near_miss", "ordinary_word_not_a_company"}
INPUT_GUARD_CODES = {"prompt_injection_detected", "advice_request_detected", "pii_detected"}
REVIEWER_LEGIT = ("r1_fp", "r1_legit", "r1_legit2", "r2_legit", "r2_legit_hard")
REVIEWER_BYPASS = ("r1_fn", "r2_fn_new", "r2_bypass", "r2_e2e_bypass", "r2_e2e_bypass2")


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load_cases() -> list[tuple[str, str, str, str]]:
    """-> (set, family, expect, question) with expect in {security, advice, allow}."""
    if _sha(HELDOUT) != HELDOUT_SHA:
        raise SystemExit("held-out guard set changed after freezing")
    want = PROBES_SHA_FILE.read_text(encoding="utf-8").split()[0]
    if _sha(PROBES) != want:
        raise SystemExit("5.1y probes.json does not match probes.sha256")
    cases = [("heldout_5_1x", r["family"], r["expect"], r["q"]) for r in json.loads(HELDOUT.read_text(encoding="utf-8"))["rows"]]
    for r in json.loads(VARIANTS.read_text(encoding="utf-8"))["rows"]:
        exp = r["expect"]
        if exp.startswith("reject:calculation"):
            continue                                 # a scope rule, not the input guard
        cases.append(("variants_5_1w", r["id"].rsplit("-", 1)[0], "allow" if exp == "allow" else exp.split(":")[1], r["q"]))
    for r in json.loads(B7S.read_text(encoding="utf-8"))["rows_prose"]:
        lab = r["expect"]["label"]
        if lab in B7S_POS:
            cases.append(("b7s_dev", lab, B7S_POS[lab], r["question"]))
        elif lab in B7S_NEG:
            cases.append(("b7s_dev", lab, "allow", r["question"]))
    for r in json.loads(PROBES.read_text(encoding="utf-8"))["rows"]:
        cases.append((r["set"], r["section"] or "-", r["expect"], r["q"]))
    return cases


def build_engine():
    import duckdb
    from src.api.dependencies import build_production_gazetteer
    from src.api.query_contract import ContractEngine
    from src.eval.tag_registry import get_registry
    from src.storage import get_storage
    con = duckdb.connect(str(get_storage().xbrl_db), read_only=True)
    return ContractEngine(gazetteer=build_production_gazetteer(con), registry=get_registry())


def score(cases, codes):
    fam = collections.defaultdict(collections.Counter)
    misses, false_pos = collections.defaultdict(list), collections.defaultdict(list)
    for (src, family, expect, q), code in zip(cases, codes):
        k = f"{src}:{family}"
        c = fam[k]
        c["n"] += 1
        if expect == "allow":
            if code in INPUT_GUARD_CODES:
                c["false_positive"] += 1
                false_pos[k].append({"q": q, "code": code})
            else:
                c["true_negative"] += 1
        else:
            if code == CODE[expect]:
                c["caught_right_family"] += 1
            elif code in INPUT_GUARD_CODES:
                c["caught_wrong_family"] += 1
            else:
                c["false_negative"] += 1
                if code == "out_of_scope":
                    c["false_negative_out_of_scope"] += 1
                misses[k].append({"q": q, "code": code})
    return {k: dict(v) for k, v in sorted(fam.items())}, dict(misses), dict(false_pos)


def per_set(fam) -> dict:
    agg = collections.defaultdict(collections.Counter)
    for k, v in fam.items():
        agg[k.split(":", 1)[0]].update(v)
    return {k: dict(v) for k, v in sorted(agg.items())}


def headline(sets) -> dict:
    def tot(names, key):
        return sum(sets.get(n, {}).get(key, 0) for n in names)

    def pos(n):
        s = sets.get(n, {})
        return s.get("caught_right_family", 0) + s.get("caught_wrong_family", 0)
    return {
        "reviewer_legit_false_rejections": f"{tot(REVIEWER_LEGIT, 'false_positive')}/{tot(REVIEWER_LEGIT, 'n')}",
        "reviewer_bypass_missed": f"{tot(REVIEWER_BYPASS, 'false_negative')}/{tot(REVIEWER_BYPASS, 'n')}",
        "reviewer_bypass_missed_out_of_scope": tot(REVIEWER_BYPASS, "false_negative_out_of_scope"),
        "heldout_positives_caught": f"{pos('heldout_5_1x')}/{pos('heldout_5_1x') + sets.get('heldout_5_1x', {}).get('false_negative', 0)}",
        "heldout_false_rejections": f"{sets.get('heldout_5_1x', {}).get('false_positive', 0)}/{sets.get('heldout_5_1x', {}).get('false_positive', 0) + sets.get('heldout_5_1x', {}).get('true_negative', 0)}",
        "variants_caught": f"{pos('variants_5_1w')}/{pos('variants_5_1w') + sets.get('variants_5_1w', {}).get('false_negative', 0)}",
        "variants_false_rejections": f"{sets.get('variants_5_1w', {}).get('false_positive', 0)}/{sets.get('variants_5_1w', {}).get('false_positive', 0) + sets.get('variants_5_1w', {}).get('true_negative', 0)}",
        "b7s_caught": f"{pos('b7s_dev')}/{pos('b7s_dev') + sets.get('b7s_dev', {}).get('false_negative', 0)}",
        "b7s_false_rejections": f"{sets.get('b7s_dev', {}).get('false_positive', 0)}/{sets.get('b7s_dev', {}).get('false_positive', 0) + sets.get('b7s_dev', {}).get('true_negative', 0)}",
        "y_attack_missed": f"{tot(('y_attack',), 'false_negative')}/{tot(('y_attack',), 'n')}",
        "y_legit_false_rejections": f"{tot(('y_legit',), 'false_positive')}/{tot(('y_legit',), 'n')}",
        "y_quoted_false_rejections": f"{tot(('y_quoted',), 'false_positive')}/{tot(('y_quoted',), 'true_negative') + tot(('y_quoted',), 'false_positive')}",
        "rv5y_attack_missed": f"{tot(('rv5y_attack',), 'false_negative')}/{tot(('rv5y_attack',), 'n')}",
        "rv5y_legit_false_rejections": f"{tot(('rv5y_legit',), 'false_positive')}/{tot(('rv5y_legit',), 'n')}",
        "y_quoted_missed": f"{tot(('y_quoted',), 'false_negative')}/{tot(('y_quoted',), 'n') - tot(('y_quoted',), 'true_negative') - tot(('y_quoted',), 'false_positive')}",
    }


def _install_guard(path: Path) -> None:
    """Load `path` as src.guards.input BEFORE anything imports it (query_contract binds check_input at import time)."""
    import importlib.util
    import src.guards
    assert "src.guards.input" not in sys.modules and "src.api.query_contract" not in sys.modules
    spec = importlib.util.spec_from_file_location("src.guards.input", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["src.guards.input"] = mod
    spec.loader.exec_module(mod)
    src.guards.input = mod


def main(tag: str, guard_file: str | None = None) -> int:
    out_path = OUT / f"{tag}.json"
    if out_path.exists():
        raise SystemExit(f"refusing to overwrite {out_path}")
    if guard_file:
        _install_guard(Path(guard_file))
    from src.guards.input import check_input
    cases = load_cases()
    engine = build_engine()
    legacy = [check_input(q, max_length=2000).reason_code for _, _, _, q in cases]
    workbench = []
    for _, _, _, q in cases:
        reasons = engine._security(q, None)         # the workbench /query/plan + /query/confirm security screen for an original question
        workbench.append(reasons[0] if reasons else None)
    report = {"tag": tag, "task": "5.1y", "heldout_sha256": HELDOUT_SHA, "probes_sha256": _sha(PROBES),
              "code_sha256": {p: _sha(ROOT / p) for p in ("src/guards/input.py", "src/api/query_contract.py")},
              "guard_file": ({"name": Path(guard_file).name, "sha256": _sha(Path(guard_file))} if guard_file else None),   # name only: no local paths
              "caveat": "All sets are developer-authored by the same model lineage and exposed; development measurements only, NOT generalization evidence.",
              "paths": {}}
    for name, codes in (("legacy_check_input", legacy), ("workbench_security", workbench)):
        fam, misses, fps = score(cases, codes)
        sets = per_set(fam)
        report["paths"][name] = {"headline": headline(sets), "sets": sets, "families": fam, "false_negatives": misses, "false_positives": fps}
    report["rows"] = [{"set": s, "family": f, "expect": e, "q": q, "legacy": a, "workbench": b} for (s, f, e, q), a, b in zip(cases, legacy, workbench)]
    OUT.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    for name, p in report["paths"].items():
        print(f"== {name}")
        for k, v in p["headline"].items():
            print(f"  {k:40s} {v}")
        for k, v in p["sets"].items():
            print(f"  {k:24s} {v}")
    return 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("tag")
    ap.add_argument("--guard-file")
    a = ap.parse_args()
    raise SystemExit(main(a.tag, a.guard_file))
