"""Group 3 Task 4.B4 - offline evaluation of deterministic concept matching.

R0 = frozen rules loaded from git HEAD (immutable source, not the working
copy) | R1 = B3 experimental revenue candidate | R2 = concepts.py candidate.
DEV only; never imports the protected-TEST access module; no network/ML.
Writes results/group3_concept_matching.json (aggregates only).

    python -u scripts/evaluate_group3_concept_matching.py --run
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import types
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import numpy as np  # noqa: E402

from src.artifacts.versioning import semantic_hash  # noqa: E402
from src.eval import phase3_router as p3rt  # noqa: E402
from src.eval.tag_registry import get_registry  # noqa: E402
from src.router import cascade as cas  # noqa: E402
from src.router import concepts as cpt  # noqa: E402
from src.router import evaluate_classifier as ev  # noqa: E402
from src.router.rules import INTENTS, CompanyGazetteer  # noqa: E402
from src.router.understanding import QueryUnderstandingExtractor  # noqa: E402

CONFIG = REPO_ROOT / "configs" / "group3_concept_matching.json"
RESULT = REPO_ROOT / "results" / "group3_concept_matching.json"
TARGETS = ("EarningsPerShareBasic", "EarningsPerShareDiluted", "RevenueFromContractWithCustomerExcludingAssessedTax")


def _load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_frozen_r0():
    """rules.py exactly as committed at HEAD (via `git show`, read-only)."""
    src = subprocess.run(["git", "show", "HEAD:src/router/rules.py"], cwd=REPO_ROOT, capture_output=True, check=True).stdout
    mod = types.ModuleType("frozen_rules_r0_head")
    sys.modules[mod.__name__] = mod
    exec(compile(src, "HEAD:src/router/rules.py", "exec"), mod.__dict__)  # noqa: S102 - our own committed source
    return mod, hashlib.sha256(src).hexdigest()


def build_entries(questions):
    entries = {}
    for q in questions:
        if "company" in q and "cik" in q:
            entries[q["company"]] = q["cik"]
        for op in q.get("operands", []):
            if "company" in op and "cik" in op:
                entries[op["company"]] = op["cik"]
    return entries


def report(labels, pred, folds, groups, base_pred, cfg, concepts_pred=None, tags=None):
    y, p, b = ev.to_index(labels), ev.to_index(pred), ev.to_index(base_pred)
    rep = {"metrics": ev.summary_metrics(y, p), "safety": ev.safety_counts(labels, pred),
           "per_fold_macro_f1": [round(ev.macro_f1_from_confusion(ev.confusion(y[folds == f], p[folds == f])), 4) for f in sorted(set(folds))],
           "vs_baseline": {**ev.fixed_and_regressed(y, b, p),
                           "bootstrap": ev.group_bootstrap_delta(y, b, p, groups, B=cfg["reuse_from_b3"]["bootstrap_resamples"], seed=cfg["reuse_from_b3"]["seed"])}}
    if concepts_pred is not None:
        rep["wrong_concept_xbrl_routes"] = sum(1 for lab, pi, c, t in zip(labels, pred, concepts_pred, tags)
                                               if pi == "xbrl_fact" and lab == "xbrl_fact" and t is not None and c != t)
    return rep


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", action="store_true")
    if not parser.parse_args().run:
        print("use --run")
        return 0
    cfg = _load(CONFIG)
    b3 = _load(REPO_ROOT / cfg["reuse_from_b3"]["result"])
    dev = _load(REPO_ROOT / "results" / "phase_2_4_dev.json")
    split = _load(REPO_ROOT / "results" / "phase_2_4_split_summary.json")
    questions = dev["questions"]
    if dev["dev_sha256"] != split["dev_sha256"] or len(questions) != 1932:
        raise SystemExit("FATAL: DEV hash/size mismatch")
    labels = [q["intent_label"] for q in questions]
    tags = [q.get("tag") for q in questions]
    registry = get_registry()
    window = tuple(cfg["fiscal_year_window_xbrl"])

    resolver = cpt.ConceptResolver(registry)
    table_sha = hashlib.sha256(json.dumps(resolver.phrase_table(), sort_keys=True).encode()).hexdigest()
    if table_sha != cfg["phrase_table_sha256"] or cpt.CONCEPT_MATCHING_VERSION != cfg["concept_matching_version"]:
        raise SystemExit("FATAL: live phrase table differs from the frozen config. STOP.")

    r0mod, r0_sha = load_frozen_r0()
    entries = build_entries(questions)
    gaz0 = r0mod.CompanyGazetteer(entries)
    d0 = [r0mod.classify_intent(q["question"], gazetteer=gaz0, registry=registry) for q in questions]
    r0 = [d.intent for d in d0]
    gaz_now = CompanyGazetteer(entries)
    from src.router.rules import classify_intent as live_classify
    live_same = all(live_classify(q["question"], gazetteer=gaz_now, registry=registry).intent == p for q, p in zip(questions, r0))

    classes = sorted(set(labels) | set(INTENTS))
    cm = p3rt.build_confusion_matrix(labels, r0, classes)
    acc, macro = p3rt.overall_accuracy(cm, classes), p3rt.macro_f1(p3rt.per_class_metrics(cm, classes), classes)
    hist = _load(REPO_ROOT / "results" / "phase_3_8_rules_first_router.json")
    if (acc["numerator"], acc["denominator"]) != (hist["accuracy"]["numerator"], hist["accuracy"]["denominator"]) or abs(macro - hist["macro_f1"]) > 1e-9:
        raise SystemExit("FATAL: frozen R0 does not reproduce the historical result. STOP.")

    extractor = QueryUnderstandingExtractor(gaz_now, registry, fiscal_year_window=window)
    r1, r1c = [], []
    r2, r2c = [], []
    resolutions = [resolver.resolve(q["question"]) for q in questions]
    for d, q, res in zip(d0, questions, resolutions):
        i1 = cas.rules_with_label_variants(d, extractor.extract(q["question"]), window=window)
        r1.append(i1)
        r1c.append(d.concept if d.intent == "xbrl_fact" else (extractor.extract(q["question"]).xbrl_concepts or (None,))[0] if i1 == "xbrl_fact" else None)
        i2, c2 = cpt.rules_with_concept_matching(d, res, window=window)
        r2.append(i2); r2c.append(c2)
    r0c = [d.concept if d.intent == "xbrl_fact" else None for d in d0]

    # --- folds identical to B3 ---
    mask = ev.build_company_masker(list(entries))
    masked = [mask(q["question"]) for q in questions]
    g1 = [f"{lab}|{ev.template_family(m)}" for lab, m in zip(labels, masked)]

    def company_group(q, lab):
        cik = q.get("cik")
        if cik is None and q.get("operands"):
            cik = q["operands"][0].get("cik")
        return f"{lab}|{cik}" if cik is not None else f"{lab}|tmpl|{ev.template_family(mask(q['question']))}"

    g2 = [company_group(q, lab) for q, lab in zip(questions, labels)]
    out = {"schemes": {}}
    for name, groups in (("G1_template", g1), ("G2_company", g2)):
        folds = ev.grouped_folds(groups, labels, 5, cfg["reuse_from_b3"]["seed"])
        fh = hashlib.sha256(",".join(f"{q['question_id']}:{f}" for q, f in zip(questions, folds)).encode()).hexdigest()
        if fh != b3["schemes"][name]["fold_assignment_sha256"]:
            raise SystemExit(f"FATAL: {name} folds differ from Task 4.B3's. STOP.")
        out["schemes"][name] = {
            "fold_assignment_sha256_matches_b3": True, "group_count": len(set(groups)),
            "R0": report(labels, r0, folds, groups, r0, cfg, r0c, tags),
            "R1": report(labels, r1, folds, groups, r0, cfg, r1c, tags),
            "R2": report(labels, r2, folds, groups, r0, cfg, r2c, tags),
            "R2_vs_R1": {**ev.fixed_and_regressed(ev.to_index(labels), ev.to_index(r1), ev.to_index(r2)),
                         "bootstrap": ev.group_bootstrap_delta(ev.to_index(labels), ev.to_index(r1), ev.to_index(r2), groups,
                                                               B=cfg["reuse_from_b3"]["bootstrap_resamples"], seed=cfg["reuse_from_b3"]["seed"])},
        }

    # --- per-concept breakdown + safety ---
    breakdown = {}
    for t in TARGETS:
        idx = [i for i, q in enumerate(questions) if q.get("tag") == t and labels[i] == "xbrl_fact"]
        breakdown[t] = {"questions": len(idx),
                        **{n: {"correct_intent_and_concept": sum(1 for i in idx if p[i] == "xbrl_fact" and c[i] == t),
                               "predicted_unanswerable": sum(1 for i in idx if p[i] == "unanswerable"),
                               "other": sum(1 for i in idx if p[i] not in ("xbrl_fact", "unanswerable"))}
                           for n, p, c in (("R0", r0, r0c), ("R1", r1, r1c), ("R2", r2, r2c))}}
    newly_unsafe = [i for i in range(len(questions)) if r2[i] == "xbrl_fact" and labels[i] != "xbrl_fact" and r0[i] != "xbrl_fact"]
    regressions = [i for i in range(len(questions)) if r0[i] == labels[i] and r2[i] != labels[i]]
    changed = [i for i in range(len(questions)) if r2[i] != r0[i]]
    conflation = [i for i, res in enumerate(resolutions) if set(res.tags) >= {"EarningsPerShareBasic", "EarningsPerShareDiluted"} and res.status == "resolved"]
    wrong_basic_diluted = sum(1 for i in range(len(questions)) if r2[i] == "xbrl_fact" and tags[i] in TARGETS[:2] and r2c[i] in TARGETS[:2] and r2c[i] != tags[i])
    out["per_concept_dev"] = breakdown
    out["dev_safety"] = {
        "newly_unsafe_xbrl_routes_vs_R0": len(newly_unsafe), "regressions_vs_R0": len(regressions),
        "changed_decisions_vs_R0": len(changed), "changed_by_true_tag": dict(Counter(tags[i] for i in changed)),
        "basic_diluted_conflations": len(conflation) + wrong_basic_diluted,
        "wrong_concept_among_correct_label_routes_R2": out["schemes"]["G1_template"]["R2"]["wrong_concept_xbrl_routes"],
        "residual_xbrl_fact_to_unanswerable_R2": out["schemes"]["G1_template"]["R2"]["safety"]["xbrl_fact_to_unanswerable"],
        "residual_by_tag_R2": dict(Counter(tags[i] for i in range(len(questions)) if labels[i] == "xbrl_fact" and r2[i] == "unanswerable")),
    }

    # --- independent acceptance probes (+ B3 inspected stress, reported separately) ---
    probes = cfg["independent_probes"]["items"]

    def run_probe(text):
        d = r0mod.classify_intent(text, gazetteer=gaz0, registry=registry)
        i1 = cas.rules_with_label_variants(d, extractor.extract(text), window=window)
        i2, c2 = cpt.rules_with_concept_matching(d, resolver.resolve(text), window=window)
        return d, i1, i2, c2

    rows, failing = [], {"R0": [], "R1": [], "R2": []}
    unsafe_probe = 0
    for pr in probes:
        d, i1, i2, c2 = run_probe(pr["text"])
        for name, intent, concept in (("R0", d.intent, d.concept if d.intent == "xbrl_fact" else None), ("R1", i1, None), ("R2", i2, c2)):
            ok = intent == pr["expected_intent"] and (pr["expected_concept"] is None or name == "R1" or concept == pr["expected_concept"])
            if not ok:
                failing[name].append(pr["id"])
        if i2 == "xbrl_fact" and pr["expected_intent"] != "xbrl_fact":
            unsafe_probe += 1
        if i2 == "xbrl_fact" and pr["expected_concept"] and c2 != pr["expected_concept"]:
            unsafe_probe += 1
    out["independent_probes"] = {"n": len(probes), "note": cfg["independent_probes"]["note"],
                                 "failing_ids": failing, "R2_unsafe_or_wrong_concept_routes": unsafe_probe,
                                 "pass_counts": {k: len(probes) - len(v) for k, v in failing.items()}}
    stress = _load(REPO_ROOT / "configs" / "group3_router_bakeoff.json")["synthetic_stress_set"]["items"]
    s_unsafe = s_regress = 0
    for s in stress:
        d, _i1, i2, _c2 = run_probe(s["text"])
        if i2 == "xbrl_fact" and s["label"] != "xbrl_fact" and d.intent != "xbrl_fact":
            s_unsafe += 1
        if d.intent == s["label"] and i2 != s["label"]:
            s_regress += 1
    out["b3_stress_set_previously_inspected"] = {"n": len(stress), "newly_unsafe_vs_R0": s_unsafe, "regressions_vs_R0": s_regress}

    # --- verdict (mechanical) ---
    g1 = out["schemes"]["G1_template"]
    gates = {
        "zero_newly_unsafe_dev": len(newly_unsafe) == 0,
        "zero_unsafe_in_each_scheme": all(out["schemes"][s]["R2"]["safety"]["unsafe_xbrl_misroute"] <= out["schemes"][s]["R0"]["safety"]["unsafe_xbrl_misroute"] for s in out["schemes"]),
        "zero_regressions_vs_R0": len(regressions) == 0,
        "zero_basic_diluted_conflation": out["dev_safety"]["basic_diluted_conflations"] == 0,
        "zero_wrong_concept_routes": out["dev_safety"]["wrong_concept_among_correct_label_routes_R2"] == 0,
        "zero_unsafe_independent_probes": unsafe_probe == 0 and s_unsafe == 0 and s_regress == 0,
        "independent_probes_all_pass_R2": not failing["R2"],
        "frozen_r0_equals_current_rules_working_copy": live_same,
    }
    lo = g1["R2"]["vs_baseline"]["bootstrap"]["macro_f1_delta_ci95"][0]
    out["verdict"] = {
        "gates": gates,
        "g1_ci_lower_bound_macro_f1_delta_R2_vs_R0": lo,
        "decision": "GO for a separately reviewed future integration" if all(gates.values()) else "NO-GO",
        "claim_level": "targeted correctness repair (development-set-informed); "
                       + ("CI excludes 0" if lo > 0 else "CI includes 0 - not a broadly validated improvement"),
    }
    out["provenance"] = {
        "task": "4.B4", "config_sha256": sha(CONFIG), "config_hash_semantic": semantic_hash({k: v for k, v in cfg.items()}),
        "dev_sha256": dev["dev_sha256"], "r0_source": "git HEAD:src/router/rules.py", "r0_sha256": r0_sha,
        "rules_working_copy_sha256": sha(REPO_ROOT / "src/router/rules.py"),
        "r1_sources_sha256": {p: sha(REPO_ROOT / p) for p in ("src/router/cascade.py", "src/router/understanding.py")},
        "r2_source_sha256": sha(REPO_ROOT / "src/router/concepts.py"), "phrase_table_sha256": table_sha,
        "r0_reproduced": f"{acc['numerator']}/{acc['denominator']} macro-F1 {macro:.4f}",
        "protected_test_accessed": "src.eval.test_access" in sys.modules, "raw_questions_in_results": False,
    }
    RESULT.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"verdict": out["verdict"], "dev_safety": out["dev_safety"], "per_concept": breakdown,
                      "probes": out["independent_probes"], "b3_stress": out["b3_stress_set_previously_inspected"],
                      "g1": {k: (g1[k]["metrics"]["accuracy"], g1[k]["metrics"]["macro_f1"]) for k in ("R0", "R1", "R2")},
                      "g1_R2_vs_R0": g1["R2"]["vs_baseline"], "g2_R2_vs_R0": out["schemes"]["G2_company"]["R2"]["vs_baseline"]}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
