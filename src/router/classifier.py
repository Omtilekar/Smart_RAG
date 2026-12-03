"""Group 3 Task 4.B3 - offline intent classifier wrapper (embedding features
+ multinomial logistic regression). Experiment boundary only: nothing under
src/api imports this, and it never loads a model itself - callers pass in a
feature matrix produced by a pinned, already-cached encoder.

Probabilities from `predict_proba` are raw model outputs, NOT assumed
calibrated; the bake-off reports ECE/Brier before any threshold is trusted.
"""

from __future__ import annotations

import numpy as np

from src.router.rules import INTENTS


class IntentLogisticClassifier:
    def __init__(self, *, C: float = 1.0, seed: int = 1729, class_weight: str | None = "balanced",
                 max_iter: int = 2000):
        self.params = {"C": C, "seed": seed, "class_weight": class_weight, "max_iter": max_iter,
                       "solver": "lbfgs", "penalty": "l2"}
        self._model = None

    def fit(self, features: np.ndarray, labels: list[str]) -> "IntentLogisticClassifier":
        from sklearn.linear_model import LogisticRegression  # lazy: keeps router import light

        unknown = set(labels) - set(INTENTS)
        if unknown:
            raise ValueError(f"labels outside the six evaluated intents: {sorted(unknown)}")
        model = LogisticRegression(C=self.params["C"], class_weight=self.params["class_weight"],
                                   max_iter=self.params["max_iter"], random_state=self.params["seed"])
        model.fit(features, labels)
        self._model = model
        return self

    def predict_proba(self, features: np.ndarray) -> np.ndarray:
        """(n, 6) in `INTENTS` order; classes unseen in fitting get probability 0."""
        if self._model is None:
            raise RuntimeError("classifier is not fitted")
        raw = self._model.predict_proba(features)
        out = np.zeros((raw.shape[0], len(INTENTS)))
        for j, name in enumerate(self._model.classes_):
            out[:, INTENTS.index(name)] = raw[:, j]
        return out

    def predict(self, features: np.ndarray) -> list[str]:
        return [INTENTS[i] for i in self.predict_proba(features).argmax(axis=1)]


__all__ = ["IntentLogisticClassifier"]
