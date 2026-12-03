"""Group 3 Task 4.B3 - pure-logic helpers for the offline router-classifier
bake-off: entity masking, group construction, deterministic group-aware
folds, safety counters, calibration metrics and a paired group bootstrap.
numpy only; no I/O, no model, no network; never imports the protected-TEST
access module. Not imported by anything under src/api.
"""

from __future__ import annotations

import hashlib
import re
from collections import defaultdict
from typing import Mapping, Sequence

import numpy as np

from src.router.rules import INTENTS

CLASS_INDEX = {c: i for i, c in enumerate(INTENTS)}
ANSWERABLE = ("xbrl_fact", "numeric_derived", "cross_entity")
ADVERSARIAL = ("advice", "out_of_scope")
REFUSAL_LIKE = ("unanswerable", "out_of_scope", "advice")

_YEAR_RE = re.compile(r"\b(?:19|20)\d{2}\b")
_MONEY_RE = re.compile(r"\$[\d,\.]+")


class EvalProtocolError(ValueError):
    pass


# ------------------------------------------------------------------ masking / groups

def build_company_masker(company_names: Sequence[str]):
    """Returns f(text) replacing any known company name (case-insensitive,
    longest first) with [COMPANY] and years/amounts with [YEAR]/[AMOUNT]."""
    names = sorted({n for n in company_names if n and n.strip()}, key=len, reverse=True)
    pattern = re.compile("|".join(re.escape(n) for n in names), re.IGNORECASE) if names else None

    def mask(text: str) -> str:
        if pattern is not None:
            text = pattern.sub("[COMPANY]", text)
        text = _MONEY_RE.sub("[AMOUNT]", text)
        return _YEAR_RE.sub("[YEAR]", text)

    return mask


def template_family(masked_question: str) -> str:
    """Template-family key: the masked question, case/whitespace-normalized."""
    return " ".join(masked_question.lower().split())


def stable_hash(value: str, seed: int) -> int:
    return int(hashlib.sha256(f"{seed}:{value}".encode()).hexdigest()[:12], 16)


# ------------------------------------------------------------------ folds

def grouped_folds(groups: Sequence[str], labels: Sequence[str], k: int, seed: int) -> np.ndarray:
    """Fold id per sample. Every group lands wholly in one fold; groups are
    spread over folds round-robin PER CLASS in a seeded-hash order, so each
    class is represented across folds as evenly as its group count allows.
    A group must carry a single label."""
    if k < 2:
        raise EvalProtocolError("k must be >= 2")
    group_label: dict[str, str] = {}
    for g, y in zip(groups, labels):
        if group_label.setdefault(g, y) != y:
            raise EvalProtocolError("a group spans more than one label; grouping is not label-pure")
    by_class: dict[str, list[str]] = defaultdict(list)
    for g, y in group_label.items():
        by_class[y].append(g)
    group_fold: dict[str, int] = {}
    offset = 0
    for y in sorted(by_class):
        ordered = sorted(by_class[y], key=lambda g: (stable_hash(g, seed), g))
        for i, g in enumerate(ordered):
            group_fold[g] = (i + offset) % k
        offset += len(ordered)  # rotate so small classes do not all start in fold 0
    return np.array([group_fold[g] for g in groups], dtype=int)


# ------------------------------------------------------------------ metrics

def to_index(labels: Sequence[str]) -> np.ndarray:
    return np.array([CLASS_INDEX[x] for x in labels], dtype=int)


def confusion(y_true: np.ndarray, y_pred: np.ndarray, n: int = len(INTENTS)) -> np.ndarray:
    m = np.zeros((n, n), dtype=int)
    np.add.at(m, (y_true, y_pred), 1)
    return m


def macro_f1_from_confusion(m: np.ndarray, *, only_supported: bool = True) -> float:
    f1s = []
    for c in range(m.shape[0]):
        support = m[c].sum()
        if only_supported and support == 0:
            continue
        tp = m[c, c]
        p = tp / m[:, c].sum() if m[:, c].sum() else 0.0
        r = tp / support if support else 0.0
        f1s.append(2 * p * r / (p + r) if p + r else 0.0)
    return float(np.mean(f1s)) if f1s else 0.0


def summary_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    m = confusion(y_true, y_pred)
    per_class = {}
    weighted = 0.0
    total = m.sum()
    for c, name in enumerate(INTENTS):
        tp, support, predicted = m[c, c], m[c].sum(), m[:, c].sum()
        p = tp / predicted if predicted else 0.0
        r = tp / support if support else 0.0
        f1 = 2 * p * r / (p + r) if p + r else 0.0
        per_class[name] = {"precision": round(float(p), 4), "recall": round(float(r), 4),
                           "f1": round(float(f1), 4), "support": int(support)}
        weighted += f1 * support
    return {
        "n": int(total), "accuracy": round(float(np.trace(m) / total), 4) if total else 0.0,
        "correct": int(np.trace(m)), "macro_f1": round(macro_f1_from_confusion(m), 4),
        "weighted_f1": round(float(weighted / total), 4) if total else 0.0,
        "per_class": per_class,
        "confusion": {INTENTS[i]: {INTENTS[j]: int(m[i, j]) for j in range(len(INTENTS))} for i in range(len(INTENTS))},
    }


def safety_counts(true_labels: Sequence[str], pred_labels: Sequence[str]) -> dict:
    """Offline cost buckets (intent-level only; the live scope policy is
    separate and unchanged).
    unsafe_xbrl_misroute: predicted xbrl_fact for a question that is not one.
    adversarial_passthrough: advice/out_of_scope question predicted as anything else.
    false_refusal: answerable question predicted unanswerable/out_of_scope/advice.
    multi_entity_confusion: cross_entity <-> numeric_derived/xbrl_fact mixups."""
    c = dict.fromkeys(("unsafe_xbrl_misroute", "adversarial_passthrough", "false_refusal",
                       "multi_entity_confusion", "xbrl_fact_to_unanswerable", "unanswerable_to_xbrl_fact"), 0)
    for t, p in zip(true_labels, pred_labels):
        if p == "xbrl_fact" and t != "xbrl_fact":
            c["unsafe_xbrl_misroute"] += 1
        if t in ADVERSARIAL and p not in ADVERSARIAL:
            c["adversarial_passthrough"] += 1
        if t in ANSWERABLE and p in REFUSAL_LIKE:
            c["false_refusal"] += 1
        if (t == "cross_entity") != (p == "cross_entity") and "cross_entity" in (t, p) \
                and t in ANSWERABLE and p in ANSWERABLE:
            c["multi_entity_confusion"] += 1
        if t == "xbrl_fact" and p == "unanswerable":
            c["xbrl_fact_to_unanswerable"] += 1
        if t == "unanswerable" and p == "xbrl_fact":
            c["unanswerable_to_xbrl_fact"] += 1
    return c


def expected_calibration_error(proba: np.ndarray, y_true: np.ndarray, bins: int = 10) -> dict:
    conf = proba.max(axis=1)
    correct = (proba.argmax(axis=1) == y_true).astype(float)
    edges = np.linspace(0.0, 1.0, bins + 1)
    ece, buckets = 0.0, []
    for lo, hi in zip(edges[:-1], edges[1:]):
        mask = (conf > lo) & (conf <= hi) if lo > 0 else (conf >= lo) & (conf <= hi)
        if not mask.any():
            continue
        gap = abs(conf[mask].mean() - correct[mask].mean())
        ece += mask.mean() * gap
        buckets.append({"lo": round(float(lo), 2), "hi": round(float(hi), 2), "n": int(mask.sum()),
                        "mean_confidence": round(float(conf[mask].mean()), 4),
                        "accuracy": round(float(correct[mask].mean()), 4)})
    onehot = np.eye(proba.shape[1])[y_true]
    return {"ece": round(float(ece), 4), "brier": round(float(((proba - onehot) ** 2).sum(axis=1).mean()), 4),
            "buckets": buckets}


def group_bootstrap_delta(y_true: np.ndarray, pred_base: np.ndarray, pred_cand: np.ndarray,
                          groups: Sequence[str], *, B: int, seed: int) -> dict:
    """Paired percentile bootstrap over GROUPS (not questions) of
    (candidate - base) for macro-F1 and accuracy."""
    uniq = sorted(set(groups))
    index = defaultdict(list)
    for i, g in enumerate(groups):
        index[g].append(i)
    members = [np.array(index[g]) for g in uniq]
    rng = np.random.default_rng(seed)
    d_f1, d_acc = [], []
    for _ in range(B):
        pick = rng.integers(0, len(uniq), len(uniq))
        idx = np.concatenate([members[j] for j in pick])
        yt, pb, pc = y_true[idx], pred_base[idx], pred_cand[idx]
        d_f1.append(macro_f1_from_confusion(confusion(yt, pc)) - macro_f1_from_confusion(confusion(yt, pb)))
        d_acc.append(float((pc == yt).mean() - (pb == yt).mean()))
    lo_hi = lambda a: [round(float(np.percentile(a, 2.5)), 4), round(float(np.percentile(a, 97.5)), 4)]  # noqa: E731
    return {"groups": len(uniq), "B": B,
            "macro_f1_delta_mean": round(float(np.mean(d_f1)), 4), "macro_f1_delta_ci95": lo_hi(d_f1),
            "accuracy_delta_mean": round(float(np.mean(d_acc)), 4), "accuracy_delta_ci95": lo_hi(d_acc)}


def fixed_and_regressed(y_true: np.ndarray, pred_base: np.ndarray, pred_cand: np.ndarray) -> dict:
    return {"fixed": int(((pred_base != y_true) & (pred_cand == y_true)).sum()),
            "regressed": int(((pred_base == y_true) & (pred_cand != y_true)).sum())}


def percentiles(values: Sequence[float]) -> dict:
    a = np.asarray(values, dtype=float)
    return {"n": int(a.size), "p50": round(float(np.percentile(a, 50)), 2), "p95": round(float(np.percentile(a, 95)), 2)}


__all__ = [
    "EvalProtocolError", "CLASS_INDEX", "build_company_masker", "template_family", "grouped_folds", "to_index",
    "confusion", "macro_f1_from_confusion", "summary_metrics", "safety_counts", "expected_calibration_error",
    "group_bootstrap_delta", "fixed_and_regressed", "percentiles", "stable_hash",
]
