"""Group 3 Task 4.B3 - pure offline cascade policies over frozen rules
decisions and classifier probabilities. No FastAPI wiring, no I/O.

These choose an INTENT label only. They cannot touch route/scope decisions:
`src.api.scope.ScopePolicy.decide` takes the question, never an intent, and
this module deliberately does not import it.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from typing import Sequence

import numpy as np

from src.router.rules import INTENTS

MIN_RULE_SUPPORT = 10
MIN_RULE_PRECISION = 0.99
THRESHOLD_GRID: tuple[float, ...] = (0.40, 0.50, 0.60, 0.70, 0.80, 0.90)
INTENT_INDEX = {c: i for i, c in enumerate(INTENTS)}


def rule_precision_table(rule_ids: Sequence[str], rule_intents: Sequence[str], true_labels: Sequence[str]) -> dict:
    """Per matched_rule: how often the rule's intent was right, on the data given."""
    stats: dict[str, Counter] = defaultdict(Counter)
    for rid, pred, true in zip(rule_ids, rule_intents, true_labels):
        stats[rid]["n"] += 1
        stats[rid]["ok"] += int(pred == true)
    return {rid: {"n": c["n"], "precision": c["ok"] / c["n"]} for rid, c in sorted(stats.items())}


def trusted_rules(table: dict, *, min_support: int = MIN_RULE_SUPPORT, min_precision: float = MIN_RULE_PRECISION) -> frozenset:
    """High-specificity rules: enough support AND precision above the bar,
    measured on calibration data only."""
    return frozenset(r for r, s in table.items() if s["n"] >= min_support and s["precision"] >= min_precision)


def cascade_h1(rule_ids, rule_intents, proba: np.ndarray, trusted: frozenset, tau: float):
    """Rules first. A trusted rule's intent stands. Otherwise the classifier
    answers only if its top probability >= tau; else fall back to the rule.
    Returns (labels, source) with source in {'rule_trusted','classifier','rule_fallback'}."""
    labels, sources = [], []
    for rid, rule_intent, p in zip(rule_ids, rule_intents, proba):
        if rid in trusted:
            labels.append(rule_intent); sources.append("rule_trusted")
        elif p.max() >= tau:
            labels.append(INTENTS[int(p.argmax())]); sources.append("classifier")
        else:
            labels.append(rule_intent); sources.append("rule_fallback")
    return labels, sources


def classifier_first_h2(rule_intents, proba: np.ndarray, tau: float):
    """Diagnostic only: classifier answers if confident, else the rule."""
    labels, sources = [], []
    for rule_intent, p in zip(rule_intents, proba):
        if p.max() >= tau:
            labels.append(INTENTS[int(p.argmax())]); sources.append("classifier")
        else:
            labels.append(rule_intent); sources.append("rule_fallback")
    return labels, sources


def choose_threshold(score_fn, true_labels: Sequence[str], grid: Sequence[float] = THRESHOLD_GRID) -> float:
    """Pick tau on CALIBRATION data: highest macro-F1 (supported classes),
    ties to the larger (more conservative) tau. `score_fn(tau) -> labels`."""
    from src.router.evaluate_classifier import confusion, macro_f1_from_confusion, to_index

    best_tau, best = grid[-1], -1.0
    y = to_index(true_labels)
    for tau in grid:
        f1 = macro_f1_from_confusion(confusion(y, to_index(score_fn(tau))))
        if f1 > best + 1e-12 or abs(f1 - best) <= 1e-12 and tau > best_tau:
            best_tau, best = tau, f1
    return float(best_tau)


def rules_with_label_variants(decision, understanding, *, window: tuple[int, int]) -> str:
    """R1 (deterministic, no ML): the frozen rules' intent, except that a
    `no_known_concept_matched` verdict is overturned to xbrl_fact when the
    Group 3.1 understanding layer resolves exactly one enabled registry
    concept (it also matches labels without their trailing parenthetical)
    and no other rule objection (year window) applies."""
    if (decision.matched_rule == "no_known_concept_matched" and len(understanding.xbrl_concepts) == 1
            and all(window[0] <= y <= window[1] for y in decision.fiscal_years)):
        return "xbrl_fact"
    return decision.intent


__all__ = [
    "rule_precision_table", "trusted_rules", "cascade_h1", "classifier_first_h2", "choose_threshold",
    "rules_with_label_variants", "THRESHOLD_GRID", "MIN_RULE_SUPPORT", "MIN_RULE_PRECISION",
]
