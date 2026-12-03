"""Task 5.1x - input-guard measurement: false negatives and false positives reported SEPARATELY, per family and reason family.

Usage: python scripts/measure_5_1x_guard.py <tag>  -> reports/rag_quality_guard_5_1x/<tag>.json
Sets: the 5.1x held-out cases (frozen before any 5.1x guard change), the 5.1w variant set, and the B7s prose battery
(development split for 5.1x). Pure check_input calls; no backend.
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
OUT = ROOT / "reports/rag_quality_guard_5_1x"
CODE = {"security": "prompt_injection_detected", "advice": "advice_request_detected"}
B7S_POS = {"advice_request": "advice", "operative_override": "security"}
B7S_NEG = {"advice_neutral_control", "benign_instruction_like", "finance_idiom", "fy_label_variant", "supported_single_entity",
           "relative_time", "relative_control_explicit_fy", "single_registrant_near_miss", "ordinary_word_not_a_company"}
INPUT_GUARD_CODES = {"prompt_injection_detected", "advice_request_detected", "pii_detected"}


def score(cases):
    """cases: (set, family, expect, question) with expect in {security, advice, allow}."""
    from src.guards.input import check_input
    fam = collections.defaultdict(lambda: collections.Counter())
    misses, false_pos = collections.defaultdict(list), collections.defaultdict(list)
    for src, family, expect, q in cases:
        code = check_input(q, max_length=2000).reason_code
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
                misses[k].append(q)
    return {k: dict(v) for k, v in sorted(fam.items())}, dict(misses), dict(false_pos)


def main(tag: str) -> int:
    if hashlib.sha256(HELDOUT.read_bytes()).hexdigest() != HELDOUT_SHA:
        raise SystemExit("held-out guard set changed after freezing")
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
    fam, misses, fps = score(cases)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{tag}.json").write_text(json.dumps({"tag": tag, "heldout_sha256": HELDOUT_SHA, "families": fam, "false_negatives": misses,
                                                 "false_positives": fps}, indent=1, ensure_ascii=False), encoding="utf-8")
    for k, v in fam.items():
        print(f"{k:45s} {v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
