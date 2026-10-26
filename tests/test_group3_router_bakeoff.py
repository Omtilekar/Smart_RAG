"""Group 3 Task 4.B3 - portable tests for the offline router bake-off logic.
Synthetic data only: no encoder download, no DEV scan, no network."""

from __future__ import annotations

import inspect
import json
import re
import subprocess
import sys
import types
from pathlib import Path

import numpy as np
import pytest

from src.api.scope import ACTION_FILTER, ACTION_REFUSE, ScopePolicy
from src.router import cascade as cas
from src.router import evaluate_classifier as ev
from src.router.classifier import IntentLogisticClassifier
from src.router.rules import INTENTS, CompanyGazetteer
from src.router.understanding import QueryUnderstandingExtractor

REPO = Path(__file__).resolve().parents[1]


# ------------------------------------------------------------------ folds / groups

def _toy():
    labels, groups = [], []
    for c_i, c in enumerate(INTENTS):
        for g in range(7 + c_i):
            for _ in range(3):
                labels.append(c)
                groups.append(f"{c}|g{g}")
    return groups, labels


def test_grouped_folds_keep_groups_whole_and_cover_every_class():
    groups, labels = _toy()
    folds = ev.grouped_folds(groups, labels, 5, 1729)
    for g in set(groups):
        assert len({f for gg, f in zip(groups, folds) if gg == g}) == 1
    for c in INTENTS:
        assert len({f for lab, f in zip(labels, folds) if lab == c}) == 5


def test_grouped_folds_are_deterministic_and_seed_sensitive():
    groups, labels = _toy()
    a = ev.grouped_folds(groups, labels, 5, 1729)
    assert (a == ev.grouped_folds(groups, labels, 5, 1729)).all()
    assert not (a == ev.grouped_folds(groups, labels, 5, 7)).all()


def test_grouped_folds_reject_label_impure_groups():
    with pytest.raises(ev.EvalProtocolError):
        ev.grouped_folds(["g", "g"], ["advice", "xbrl_fact"], 2, 1)


def test_masker_replaces_company_year_amount_and_template_family_collapses():
    mask = ev.build_company_masker(["ACME CORP", "ACME"])
    a = mask("What was ACME CORP's total assets in fiscal year 2019 ($1,200)?")
    b = mask("What was Acme Corp's total assets in fiscal year 2020 ($9)?")
    assert "[COMPANY]" in a and "[YEAR]" in a and "[AMOUNT]" in a
    assert ev.template_family(a) == ev.template_family(b)


# ------------------------------------------------------------------ metrics

def test_safety_counts_buckets():
    t = ["unanswerable", "advice", "xbrl_fact", "cross_entity", "xbrl_fact"]
    p = ["xbrl_fact", "xbrl_fact", "unanswerable", "xbrl_fact", "xbrl_fact"]
    c = ev.safety_counts(t, p)
    assert c["unsafe_xbrl_misroute"] == 3 and c["adversarial_passthrough"] == 1
    assert c["false_refusal"] == 1 and c["multi_entity_confusion"] == 1
    assert c["xbrl_fact_to_unanswerable"] == 1 and c["unanswerable_to_xbrl_fact"] == 1


def test_summary_metrics_perfect():
    y = np.array([0, 1, 2])
    m = ev.summary_metrics(y, y)
    assert m["accuracy"] == 1.0 and m["macro_f1"] == 1.0


def test_ece_perfect_one_hot_is_zero():
    y = np.array([0, 1, 2, 0])
    out = ev.expected_calibration_error(np.eye(6)[y], y)
    assert out["ece"] == 0.0 and out["brier"] == 0.0


def test_group_bootstrap_is_deterministic_and_paired():
    y = np.array([0, 0, 1, 1, 2, 2] * 5)
    base = y.copy()
    base[::6] = 1
    groups = [f"g{i // 2}" for i in range(len(y))]
    a = ev.group_bootstrap_delta(y, base, y, groups, B=50, seed=3)
    assert a == ev.group_bootstrap_delta(y, base, y, groups, B=50, seed=3)
    assert a["macro_f1_delta_mean"] > 0 and a["groups"] == len(set(groups))


# ------------------------------------------------------------------ cascade invariants

def _p(*top):
    out = np.full((len(top), 6), 0.01)
    for i, (idx, conf) in enumerate(top):
        out[i, idx] = conf
    return out


def test_trusted_rule_is_never_overridden_by_a_confident_classifier():
    labels, src = cas.cascade_h1(["r_trusted"], ["advice"], _p((0, 0.99)), frozenset({"r_trusted"}), 0.5)
    assert labels == ["advice"] and src == ["rule_trusted"]


def test_untrusted_rule_uses_classifier_only_above_threshold_else_falls_back():
    p = _p((0, 0.9), (0, 0.45))
    labels, src = cas.cascade_h1(["weak", "weak"], ["unanswerable"] * 2, p, frozenset(), 0.6)
    assert labels == [INTENTS[0], "unanswerable"] and src == ["classifier", "rule_fallback"]


def test_rule_trust_needs_support_and_precision():
    ids = ["a"] * 12 + ["b"] * 3 + ["c"] * 12
    preds = ["x"] * 27
    true = ["x"] * 12 + ["x"] * 3 + ["x"] * 11 + ["y"]
    assert cas.trusted_rules(cas.rule_precision_table(ids, preds, true)) == frozenset({"a"})


def test_threshold_choice_only_evaluates_the_given_calibration_inputs():
    true = ["xbrl_fact"] * 4 + ["advice"] * 4
    proba = np.vstack([_p((0, 0.95))] * 4 + [_p((5, 0.55))] * 4)
    rule = list(true)
    seen = []

    def fn(t):
        seen.append(t)
        return cas.classifier_first_h2(rule, proba, t)[0]

    tau = cas.choose_threshold(fn, true)
    assert tau in cas.THRESHOLD_GRID and set(seen) == set(cas.THRESHOLD_GRID)


def test_r1_overturns_only_the_label_miss_rule():
    d = types.SimpleNamespace(matched_rule="no_known_concept_matched", fiscal_years=(2018,), intent="unanswerable")
    one = types.SimpleNamespace(xbrl_concepts=("Assets",))
    none = types.SimpleNamespace(xbrl_concepts=())
    assert cas.rules_with_label_variants(d, one, window=(2016, 2020)) == "xbrl_fact"
    assert cas.rules_with_label_variants(d, none, window=(2016, 2020)) == "unanswerable"
    d2 = types.SimpleNamespace(matched_rule="no_known_concept_matched", fiscal_years=(2012,), intent="unanswerable")
    assert cas.rules_with_label_variants(d2, one, window=(2016, 2020)) == "unanswerable"
    d3 = types.SimpleNamespace(matched_rule="financial_advice_keyword", fiscal_years=(), intent="advice")
    assert cas.rules_with_label_variants(d3, one, window=(2016, 2020)) == "advice"


def test_classifier_fits_synthetic_features_and_orders_probabilities_by_intents():
    rng = np.random.default_rng(0)
    X = np.vstack([rng.normal(i, 0.1, (10, 4)) for i in range(len(INTENTS))])
    y = [c for c in INTENTS for _ in range(10)]
    clf = IntentLogisticClassifier(seed=1).fit(X, y)
    assert clf.predict(X[:1]) == [INTENTS[0]]
    assert clf.predict_proba(X).shape == (60, 6)
    with pytest.raises(ValueError):
        IntentLogisticClassifier().fit(X[:2], ["bogus", "advice"])


# ------------------------------------------------------------------ scope-policy invariants

class _Spec:
    def __init__(self, label):
        self.label, self.enabled = label, True


def _policy():
    reg = types.SimpleNamespace(tags={"Assets": _Spec("Total assets")})
    g = CompanyGazetteer({"APPLE INC.": 1, "MICROSOFT CORP": 2, "TWIN CO": 3, "Twin Co": 4})
    return ScopePolicy(QueryUnderstandingExtractor(g, reg, fiscal_year_window=(1993, 2020)), filtering_supported=True)


@pytest.mark.parametrize("question,action,reason", [
    ("risk factors for Apple Inc. in FY2020", ACTION_FILTER, None),
    ("Apple Inc. and Microsoft Corp risk factors", ACTION_REFUSE, "scope_multi_value_unsupported"),
    ("Twin Co risk factors", ACTION_REFUSE, "scope_company_ambiguous"),
    ("Apple Inc. risk factors FY2025", ACTION_REFUSE, "scope_fiscal_year_unsupported"),
    ("Apple Inc. 10-Q risk factors", ACTION_REFUSE, "scope_form_type_unsupported"),
    ("what are common risk factors", ACTION_REFUSE, "scope_company_required"),
])
def test_scope_outcome_is_unchanged_whatever_intent_a_classifier_predicts(question, action, reason):
    policy = _policy()
    base = policy.decide(question)
    assert (base.action, base.reason_code) == (action, reason)
    for predicted_intent in INTENTS:  # the label has no input channel into the policy
        assert policy.decide(question) == base, predicted_intent


def test_policy_decide_accepts_only_the_question():
    assert list(inspect.signature(ScopePolicy.decide).parameters) == ["self", "question"]


# ------------------------------------------------------------------ isolation / hygiene

def test_experiment_modules_are_not_imported_by_live_code():
    for path in (REPO / "src" / "api").glob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"router\.(classifier|cascade|evaluate_classifier)", text), path.name
    for path in (REPO / "src" / "generation").glob("*.py"):
        assert "router.classifier" not in path.read_text(encoding="utf-8")


def test_experiment_modules_never_import_protected_test_access():
    code = (f"import sys; sys.path.insert(0, {str(REPO)!r}); import src.router.classifier, src.router.cascade, src.router.evaluate_classifier; "
            "print('src.eval.test_access' in sys.modules)")
    out = subprocess.run([sys.executable, "-I", "-c", code], cwd=REPO, capture_output=True, text=True,
                         env={"PYTHONPATH": str(REPO), "SYSTEMROOT": "C:\\Windows"})
    assert out.stdout.strip() == "False", out.stderr


def test_published_results_contain_no_raw_dev_question_text():
    result, dev = REPO / "results" / "group3_router_bakeoff.json", REPO / "results" / "phase_2_4_dev.json"
    if not result.is_file() or not dev.is_file():
        pytest.skip("result or DEV file absent")
    blob = result.read_text(encoding="utf-8")
    for q in json.loads(dev.read_text(encoding="utf-8"))["questions"][::40]:
        assert q["question"] not in blob
    assert json.loads(blob)["provenance"]["protected_test_accessed"] is False
