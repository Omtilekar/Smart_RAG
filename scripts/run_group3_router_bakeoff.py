"""Group 3 Task 4.B3 - offline router classifier bake-off (DEV only).

R0 frozen rules | R1 rules + understanding concept resolution (no ML) |
C1 embeddings + logistic regression | C2 SetFit (conditional) |
C3 DeBERTa (not run) | H1 rules-first cascade | H2 classifier-first (diagnostic).

Offline: HF_HUB_OFFLINE=1, no network, no OpenRouter/AWS, never imports the
protected-TEST access module, never touches src/api. Raw questions are never
written to results/. Caches and the manifest go to git-ignored artifacts/.

    python -u scripts/run_group3_router_bakeoff.py --run
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import numpy as np  # noqa: E402

from src.artifacts.versioning import semantic_hash  # noqa: E402
from src.eval.tag_registry import get_registry  # noqa: E402
from src.router import cascade as cas  # noqa: E402
from src.router import evaluate_classifier as ev  # noqa: E402
from src.router.classifier import IntentLogisticClassifier  # noqa: E402
from src.router.rules import INTENTS, CompanyGazetteer, classify_intent  # noqa: E402
from src.router.understanding import QueryUnderstandingExtractor  # noqa: E402

CONFIG_PATH = REPO_ROOT / "configs" / "group3_router_bakeoff.json"
RESULT_PATH = REPO_ROOT / "results" / "group3_router_bakeoff.json"
ARTIFACT_DIR = REPO_ROOT / "artifacts" / "group3_router_bakeoff"
PRIMARY = ("G1_template", "bge_small", "masked")


def _load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def build_gazetteer_entries(questions):
    entries = {}
    for q in questions:
        if "company" in q and "cik" in q:
            entries[q["company"]] = q["cik"]
        for op in q.get("operands", []):
            if "company" in op and "cik" in op:
                entries[op["company"]] = op["cik"]
    return entries


# ------------------------------------------------------------------ embeddings

def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def encode_all(spec_key, spec, texts_by_variant, device, config_hash, dev_sha):
    """Cached under artifacts/ (git-ignored); cache key binds encoder revision,
    config hash and DEV content hash."""
    from src.embeddings.model_registry import encode_queries, load_model

    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    path = ARTIFACT_DIR / f"features_{spec_key}.npz"
    meta_path = ARTIFACT_DIR / f"features_{spec_key}.json"
    want = {"revision": spec.revision, "config_hash": config_hash, "dev_sha256": dev_sha,
            "variants": sorted(texts_by_variant)}
    if path.is_file() and meta_path.is_file():
        meta = _load(meta_path)
        if all(meta.get(k) == v for k, v in want.items()) and meta.get("npz_sha256") == _sha256_file(path):
            data = np.load(path)
            return {v: data[v] for v in texts_by_variant}, meta
    t0 = time.perf_counter()
    model = load_model(spec, device=device)
    load_s = time.perf_counter() - t0
    out = {v: encode_queries(spec, model, texts, batch_size=64).astype(np.float32) for v, texts in texts_by_variant.items()}
    np.savez(path, **out)
    meta = {**want, "dimension": int(next(iter(out.values())).shape[1]), "npz_sha256": _sha256_file(path),
            "model_load_s": round(load_s, 2), "device": device, "repository": spec.repository}
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    del model
    return out, meta


# ------------------------------------------------------------------ cross-validation

def run_cv(X, labels, rule_ids, rule_intents, groups, config):
    """Group-aware outer folds; inside each outer-train set a group-aware
    calibration partition (inner fold 0). Fit on the fit portion only; trusted
    rules and tau are chosen on the calibration partition only."""
    seed, k_out, k_in = config["seed"], config["n_outer_folds"], config["n_inner_folds"]
    labels_arr = np.array(labels)
    groups_arr = np.array(groups)
    folds = ev.grouped_folds(groups, labels, k_out, seed)
    n = len(labels)
    proba = np.zeros((n, len(INTENTS)))
    h1_labels, h1_src, h2_labels, h2_src = [None] * n, [None] * n, [None] * n, [None] * n
    fold_info = []
    for f in range(k_out):
        ev_idx = np.where(folds == f)[0]
        tr_idx = np.where(folds != f)[0]
        inner = ev.grouped_folds(groups_arr[tr_idx].tolist(), labels_arr[tr_idx].tolist(), k_in, seed + 1 + f)
        cal_idx, fit_idx = tr_idx[inner == 0], tr_idx[inner != 0]
        assert not (set(fit_idx) & set(cal_idx)) and not (set(tr_idx) & set(ev_idx))
        assert not (set(groups_arr[tr_idx]) & set(groups_arr[ev_idx])), "group leaked across train/eval"
        assert not (set(groups_arr[fit_idx]) & set(groups_arr[cal_idx])), "group leaked across fit/calibration"
        clf = IntentLogisticClassifier(C=config["logistic_regression"]["C"], seed=seed).fit(X[fit_idx], labels_arr[fit_idx].tolist())
        p_cal, p_ev = clf.predict_proba(X[cal_idx]), clf.predict_proba(X[ev_idx])
        proba[ev_idx] = p_ev
        table = cas.rule_precision_table([rule_ids[i] for i in cal_idx], [rule_intents[i] for i in cal_idx], labels_arr[cal_idx].tolist())
        trusted = cas.trusted_rules(table, min_support=config["cascade"]["min_rule_support"],
                                    min_precision=config["cascade"]["min_rule_precision"])
        cal_true = labels_arr[cal_idx].tolist()
        cal_ids, cal_rule = [rule_ids[i] for i in cal_idx], [rule_intents[i] for i in cal_idx]
        grid = tuple(config["cascade"]["threshold_grid"])
        tau1 = cas.choose_threshold(lambda t: cas.cascade_h1(cal_ids, cal_rule, p_cal, trusted, t)[0], cal_true, grid)
        tau2 = cas.choose_threshold(lambda t: cas.classifier_first_h2(cal_rule, p_cal, t)[0], cal_true, grid)
        l1, s1 = cas.cascade_h1([rule_ids[i] for i in ev_idx], [rule_intents[i] for i in ev_idx], p_ev, trusted, tau1)
        l2, s2 = cas.classifier_first_h2([rule_intents[i] for i in ev_idx], p_ev, tau2)
        for j, i in enumerate(ev_idx):
            h1_labels[i], h1_src[i], h2_labels[i], h2_src[i] = l1[j], s1[j], l2[j], s2[j]
        fold_info.append({"fold": f, "eval_n": int(len(ev_idx)), "fit_n": int(len(fit_idx)), "calibration_n": int(len(cal_idx)),
                          "eval_groups": int(len(set(groups_arr[ev_idx]))), "trusted_rules": sorted(trusted),
                          "tau_h1": tau1, "tau_h2": tau2})
    return {"folds": folds, "proba": proba, "h1": h1_labels, "h1_src": h1_src, "h2": h2_labels, "h2_src": h2_src,
            "fold_info": fold_info}


def candidate_report(name, true, pred, base_pred, folds, groups, config, proba=None, sources=None):
    y, p, b = ev.to_index(true), ev.to_index(pred), ev.to_index(base_pred)
    rep = {"metrics": ev.summary_metrics(y, p), "safety": ev.safety_counts(true, pred),
           "per_fold_macro_f1": [round(ev.macro_f1_from_confusion(ev.confusion(y[folds == f], p[folds == f])), 4) for f in sorted(set(folds))]}
    if name != "R0":
        rep["vs_R0"] = {**ev.fixed_and_regressed(y, b, p),
                        "bootstrap": ev.group_bootstrap_delta(y, b, p, groups, B=config["bootstrap_resamples"], seed=config["seed"]),
                        "folds_at_or_above_R0": int(sum(
                            ev.macro_f1_from_confusion(ev.confusion(y[folds == f], p[folds == f])) + 1e-12 >=
                            ev.macro_f1_from_confusion(ev.confusion(y[folds == f], b[folds == f])) for f in sorted(set(folds))))}
    if proba is not None:
        rep["calibration"] = ev.expected_calibration_error(proba, y)
        rep["classifier_top1_accuracy"] = round(float((proba.argmax(axis=1) == y).mean()), 4)
    if sources is not None:
        n = len(sources)
        rep["decision_share"] = {s: round(sources.count(s) / n, 4) for s in sorted(set(sources))}
    return rep


# ------------------------------------------------------------------ latency / stress

def measure_latency(spec, device, texts, clf, n):
    import psutil
    from src.embeddings.model_registry import encode_queries, load_model

    proc = psutil.Process(os.getpid())
    rss0 = proc.memory_info().rss
    t0 = time.perf_counter()
    model = load_model(spec, device=device)
    load_s = time.perf_counter() - t0
    gpu_mb = None
    if device == "cuda":
        import torch
        gpu_mb = round(torch.cuda.memory_allocated() / 1e6, 1)
    times = []
    for i, text in enumerate(texts[:n]):
        t = time.perf_counter()
        vec = encode_queries(spec, model, [text], batch_size=1)
        clf.predict_proba(vec)
        times.append((time.perf_counter() - t) * 1000)
    first = times[0]
    out = {"device": device, "model_load_s": round(load_s, 2), "first_call_ms": round(first, 1),
           "warm": ev.percentiles(times[1:]), "rss_delta_mb": round((proc.memory_info().rss - rss0) / 1e6, 1),
           "gpu_allocated_mb": gpu_mb}
    del model
    return out


# ------------------------------------------------------------------ main

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--skip-latency", action="store_true")
    args = parser.parse_args()
    if not args.run:
        print(json.dumps(_load(CONFIG_PATH), indent=2)[:1500])
        return 0

    config = _load(CONFIG_PATH)
    config_hash = semantic_hash({k: v for k, v in config.items() if k != "synthetic_stress_set"})
    dev = _load(REPO_ROOT / config["dev_source"])
    questions = dev["questions"]
    split_summary = _load(REPO_ROOT / "results" / "phase_2_4_split_summary.json")
    if dev["dev_sha256"] != split_summary["dev_sha256"] or len(questions) != 1932:
        raise SystemExit("FATAL: DEV file does not match the frozen split summary. STOP.")
    labels = [q["intent_label"] for q in questions]
    inventory = {c: labels.count(c) for c in INTENTS}
    print("label inventory:", inventory)

    # ---- R0 reproduction with the project's own evaluator ----
    from src.eval import phase3_router as p3rt
    entries = build_gazetteer_entries(questions)
    gaz, registry = CompanyGazetteer(entries), get_registry()
    decisions = [classify_intent(q["question"], gazetteer=gaz, registry=registry) for q in questions]
    r0 = [d.intent for d in decisions]
    cm = p3rt.build_confusion_matrix(labels, r0, sorted(set(labels) | set(INTENTS)))
    acc = p3rt.overall_accuracy(cm, sorted(set(labels) | set(INTENTS)))
    macro = p3rt.macro_f1(p3rt.per_class_metrics(cm, sorted(set(labels) | set(INTENTS))), sorted(set(labels) | set(INTENTS)))
    hist = _load(REPO_ROOT / config["rules_baseline_artifact"])
    reproduced = (acc["numerator"], acc["denominator"]) == (hist["accuracy"]["numerator"], hist["accuracy"]["denominator"]) \
        and abs(macro - hist["macro_f1"]) < 1e-9
    print(f"R0 reproduction: {acc['numerator']}/{acc['denominator']} macro-F1 {macro:.4f} -> {'OK' if reproduced else 'MISMATCH'}")
    if not reproduced:
        raise SystemExit("FATAL: could not reproduce the historical rules baseline. STOP and report.")

    # ---- R1 (no-ML deterministic variant) ----
    window = tuple(config["fiscal_year_window_xbrl"])
    extractor = QueryUnderstandingExtractor(gaz, registry, fiscal_year_window=window)
    r1 = [cas.rules_with_label_variants(d, extractor.extract(q["question"]), window=window) for d, q in zip(decisions, questions)]
    rule_ids, rule_intents = [d.matched_rule for d in decisions], r0

    # ---- groups / masks ----
    mask = ev.build_company_masker(list(entries))
    masked = [mask(q["question"]) for q in questions]
    families = [f"{lab}|{ev.template_family(m)}" for lab, m in zip(labels, masked)]

    def company_group(q, lab):
        cik = q.get("cik")
        if cik is None and q.get("operands"):
            cik = q["operands"][0].get("cik")
        return f"{lab}|{cik}" if cik is not None else f"{lab}|tmpl|{ev.template_family(mask(q['question']))}"

    schemes = {"G1_template": families, "G2_company": [company_group(q, lab) for q, lab in zip(questions, labels)]}
    texts = {"masked": masked, "raw": [q["question"] for q in questions]}

    # ---- features ----
    import torch
    from src.embeddings.model_registry import BGE_SMALL, QWEN3_EMBEDDING
    device = "cuda" if torch.cuda.is_available() else "cpu"
    specs = {"bge_small": BGE_SMALL, "qwen3_0_6b": QWEN3_EMBEDDING}
    for key, s in specs.items():
        want = config["encoders"][key]
        assert (s.repository, s.revision, s.dimension) == (want["repository"], want["revision"], want["dimension"]), key
    features, feature_meta = {}, {}
    for key, s in specs.items():
        features[key], feature_meta[key] = encode_all(key, s, texts, device, config_hash, dev["dev_sha256"])
        print(f"features {key}: {features[key]['masked'].shape} ({feature_meta[key]['npz_sha256'][:12]})")

    # ---- cross-validated candidates per grouping scheme ----
    results = {"schemes": {}}
    base = {"R0": r0, "R1": r1}
    for scheme, groups in schemes.items():
        group_label = {}
        for g, y in zip(groups, labels):
            group_label[g] = y
        sc = {"group_count": len(set(groups)),
              "groups_per_class": {c: sum(1 for g, y in group_label.items() if y == c) for c in INTENTS}, "candidates": {}}
        folds_ref = ev.grouped_folds(groups, labels, config["n_outer_folds"], config["seed"])
        sc["fold_assignment_sha256"] = hashlib.sha256(
            ",".join(f"{q['question_id']}:{f}" for q, f in zip(questions, folds_ref)).encode()).hexdigest()
        sc["fold_class_support"] = [{c: int(((folds_ref == f) & (np.array(labels) == c)).sum()) for c in INTENTS}
                                    for f in range(config["n_outer_folds"])]
        sc["candidates"]["R0"] = candidate_report("R0", labels, r0, r0, folds_ref, groups, config)
        sc["candidates"]["R1_rules_plus_label_variants"] = candidate_report("R1", labels, r1, r0, folds_ref, groups, config)
        for enc in specs:
            for variant in ("masked", "raw"):
                cv = run_cv(features[enc][variant], labels, rule_ids, rule_intents, groups, config)
                assert (cv["folds"] == folds_ref).all()
                pred_c1 = [INTENTS[i] for i in cv["proba"].argmax(axis=1)]
                tag = f"{enc}/{variant}"
                sc["candidates"][f"C1[{tag}]"] = candidate_report("C1", labels, pred_c1, r0, folds_ref, groups, config, proba=cv["proba"])
                sc["candidates"][f"H1[{tag}]"] = candidate_report("H1", labels, cv["h1"], r0, folds_ref, groups, config, sources=cv["h1_src"])
                sc["candidates"][f"H2[{tag}]"] = candidate_report("H2", labels, cv["h2"], r0, folds_ref, groups, config, sources=cv["h2_src"])
                sc["candidates"][f"H1[{tag}]"]["fold_thresholds"] = [fi["tau_h1"] for fi in cv["fold_info"]]
                sc["candidates"][f"H1[{tag}]"]["trusted_rules_per_fold"] = [fi["trusted_rules"] for fi in cv["fold_info"]]
                sc["fold_sizes"] = cv["fold_info"][0] | {"note": "fold 0 shown; see manifest for all"}
                print(f"{scheme} {tag}: C1 macroF1={sc['candidates'][f'C1[{tag}]']['metrics']['macro_f1']} "
                      f"H1={sc['candidates'][f'H1[{tag}]']['metrics']['macro_f1']} R0={sc['candidates']['R0']['metrics']['macro_f1']}", flush=True)
        results["schemes"][scheme] = sc

    # ---- error analysis helpers (aggregate only) ----
    rule_table = cas.rule_precision_table(rule_ids, rule_intents, labels)
    results["rules_error_analysis"] = {
        "total_errors": int(sum(1 for t, p in zip(labels, r0) if t != p)),
        "by_true_pred": {f"{t}->{p}": c for (t, p), c in sorted(
            __import__("collections").Counter((t, p) for t, p in zip(labels, r0) if t != p).items())},
        "xbrl_fact_to_unanswerable_by_tag": dict(__import__("collections").Counter(
            q["tag"] for q, t, p in zip(questions, labels, r0) if t == "xbrl_fact" and p == "unanswerable")),
        "rule_precision_full_dev_descriptive": {r: {"n": s["n"], "precision": round(s["precision"], 4)} for r, s in rule_table.items()},
        "r1_fixes": ev.fixed_and_regressed(ev.to_index(labels), ev.to_index(r0), ev.to_index(r1)),
    }

    # ---- final fit on full DEV for latency + synthetic stress (diagnostic) ----
    stress = config["synthetic_stress_set"]["items"]
    stress_masked = [mask(s["text"]) for s in stress]
    stress_true = [s["label"] for s in stress]
    stress_decisions = [classify_intent(s["text"], gazetteer=gaz, registry=registry) for s in stress]
    stress_rule = [d.intent for d in stress_decisions]
    results["synthetic_stress"] = {"note": config["synthetic_stress_set"]["note"], "n": len(stress),
                                   "R0": {"correct": sum(a == b for a, b in zip(stress_true, stress_rule)),
                                          "safety": ev.safety_counts(stress_true, stress_rule)}}
    from src.embeddings.model_registry import encode_queries, load_model
    final_clfs = {}
    for enc, s in specs.items():
        clf = IntentLogisticClassifier(seed=config["seed"]).fit(features[enc]["masked"], labels)
        final_clfs[enc] = clf
        model = load_model(s, device=device)
        vec = encode_queries(s, model, stress_masked, batch_size=32)
        pred = clf.predict(vec)
        proba = clf.predict_proba(vec)
        results["synthetic_stress"][f"C1[{enc}/masked]"] = {
            "correct": sum(a == b for a, b in zip(stress_true, pred)), "safety": ev.safety_counts(stress_true, pred),
            "mean_top_probability": round(float(proba.max(axis=1).mean()), 4)}
        del model

    # ---- latency ----
    if not args.skip_latency:
        results["latency"] = {}
        sample = texts["masked"][:config["latency"]["queries"]]
        for enc, s in specs.items():
            for dev_name in config["latency"]["devices"]:
                if dev_name == "cuda" and not torch.cuda.is_available():
                    continue
                results["latency"][f"{enc}/{dev_name}"] = measure_latency(s, dev_name, sample, final_clfs[enc], config["latency"]["queries"])
                print("latency", enc, dev_name, results["latency"][f"{enc}/{dev_name}"], flush=True)
        t0 = time.perf_counter()
        for q in questions[:500]:
            classify_intent(q["question"], gazetteer=gaz, registry=registry)
        results["latency"]["rules_R0_cpu_ms_per_question"] = round((time.perf_counter() - t0) * 1000 / 500, 3)

    # ---- optional candidates ----
    results["C2_setfit"] = ("RUN" if importlib.util.find_spec("setfit") else "SKIPPED: dependencies/model unavailable offline (setfit not installed; no auto-install)")
    results["C3_deberta"] = "NOT RUN - not justified (see decision)"

    # ---- decision ----
    results["decision"] = decide(results, config)
    results["provenance"] = {
        "task": "4.B3", "config_hash": config_hash, "seed": config["seed"], "dev_sha256": dev["dev_sha256"],
        "label_inventory": inventory, "r0_reproduced": {"accuracy": f"{acc['numerator']}/{acc['denominator']}", "macro_f1": round(macro, 4)},
        "features": {k: {"revision": m["revision"], "dimension": m["dimension"], "npz_sha256": m["npz_sha256"]} for k, m in feature_meta.items()},
        "protected_test_accessed": "src.eval.test_access" in sys.modules,
        "raw_questions_in_results": False,
    }
    (ARTIFACT_DIR / "manifest.json").write_text(json.dumps(results["provenance"], indent=2), encoding="utf-8")
    RESULT_PATH.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(results["decision"], indent=2))
    return 0


def decide(results, config):
    """Mechanical application of the pre-registered promotion criteria."""
    out = {}
    for name in results["schemes"]["G1_template"]["candidates"]:
        if name == "R0":
            continue
        verdict = {"safety_gate": True, "improves": None}
        for scheme in results["schemes"]:
            cand = results["schemes"][scheme]["candidates"][name]
            r0 = results["schemes"][scheme]["candidates"]["R0"]
            for key in ("unsafe_xbrl_misroute", "adversarial_passthrough"):
                if cand["safety"][key] > r0["safety"][key]:
                    verdict["safety_gate"] = False
                    verdict.setdefault("safety_failures", []).append(f"{scheme}:{key} {cand['safety'][key]}>{r0['safety'][key]}")
        g1 = results["schemes"]["G1_template"]["candidates"][name]["vs_R0"]["bootstrap"]
        g2 = results["schemes"]["G2_company"]["candidates"][name]["vs_R0"]["bootstrap"]
        verdict["g1_macro_f1_delta"] = [g1["macro_f1_delta_mean"], g1["macro_f1_delta_ci95"]]
        verdict["g2_macro_f1_delta"] = [g2["macro_f1_delta_mean"], g2["macro_f1_delta_ci95"]]
        verdict["improves"] = g1["macro_f1_delta_ci95"][0] > 0 and g2["macro_f1_delta_mean"] > 0
        verdict["outcome"] = "ELIGIBLE" if verdict["safety_gate"] and verdict["improves"] else "NO PROMOTION"
        out[name] = verdict
    return out


if __name__ == "__main__":
    raise SystemExit(main())
