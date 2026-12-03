"""Task 5.1y - pure statistic helpers of scripts/assess_5_1y_retrieval.py (portable: no stored results, index or model needed)."""
from __future__ import annotations

import importlib.util
import math
import sys
from pathlib import Path

import pytest

_PATH = Path(__file__).resolve().parents[1] / "scripts" / "assess_5_1y_retrieval.py"


def _load():
    spec = importlib.util.spec_from_file_location("assess_5_1y_retrieval", _PATH)
    mod = importlib.util.module_from_spec(spec)
    dont = sys.dont_write_bytecode
    try:
        spec.loader.exec_module(mod)          # module import has no side effects beyond constants
    finally:
        sys.dont_write_bytecode = dont
    return mod


A = _load()


def test_first_gold_rank_and_rank_metrics_on_a_toy_ranked_list():
    ranked = ["c1", "c2", "g1", "c4", "c5", "c6", "g2", "c8", "c9", "c10"]
    assert A.first_gold_rank(ranked, {"g1", "g2"}) == 3
    assert A.first_gold_rank(ranked, {"zz"}) is None
    m = A.rank_metrics([3, None, 7, 1])
    assert m["n"] == 4 and m["hits@10"] == 3
    assert m["R@5"] == pytest.approx(2 / 4) and m["R@10"] == pytest.approx(3 / 4)
    assert m["MRR@10"] == pytest.approx((1 / 3 + 1 / 7 + 1) / 4)
    assert m["MRR@5"] == pytest.approx((1 / 3 + 1) / 4)
    assert A.rr_at(11) == 0.0 and A.hit_at(None, 10) == 0.0 and A.hit_at(10, 10) == 1.0


def test_exact_mcnemar_and_sign_test_known_values():
    # 11 vs 3 discordant pairs: 2 * sum_{i<=3} C(14, i) / 2^14 = 940 / 16384
    assert A.binom_two_sided(11, 3) == pytest.approx(940 / 16384)
    assert A.binom_two_sided(0, 6) == pytest.approx(2 / 64)
    assert A.binom_two_sided(0, 0) == 1.0 and A.binom_two_sided(4, 4) == 1.0
    a = [True] * 11 + [False] * 3 + [True] * 20 + [False] * 16
    b = [False] * 11 + [True] * 3 + [True] * 20 + [False] * 16
    m = A.mcnemar_exact(a, b)
    assert (m["a_only"], m["b_only"], m["both"], m["neither"]) == (11, 3, 20, 16)
    assert m["exact_p_two_sided"] == pytest.approx(940 / 16384)
    s = A.sign_test([1.0, 0.5, 0.2, 0.0], [0.5, 0.5, 1.0, 0.0])
    assert (s["wins"], s["losses"], s["ties"], s["sign_p_two_sided"]) == (1, 1, 2, 1.0)


def test_paired_bootstrap_is_deterministic_for_a_fixed_seed():
    d = [1, 0, 0, -1, 1, 1, 0, 0, 1, 0] * 3
    r1 = A.paired_bootstrap(d, reps=2000, seed=20261129)
    r2 = A.paired_bootstrap(d, reps=2000, seed=20261129)
    assert r1 == r2
    assert r1["diff"] == pytest.approx(sum(d) / len(d))
    assert r1["ci95"][0] <= r1["diff"] <= r1["ci95"][1]
    assert A.paired_bootstrap(d, reps=2000, seed=1) != r1
    strata = ["E"] * 20 + ["V"] * 10
    s1 = A.paired_bootstrap(d, reps=2000, seed=20261129, strata=strata)
    assert s1 == A.paired_bootstrap(d, reps=2000, seed=20261129, strata=strata)
    const = A.paired_bootstrap([0.5] * 12, reps=500)
    assert const["ci95"] == [0.5, 0.5] and const["boot_frac_le_0"] == 0.0


def test_clopper_pearson_and_conditional_ci():
    lo, hi = A.clopper_pearson(0, 10)
    assert lo == 0.0 and hi == pytest.approx(1 - 0.025 ** (1 / 10), abs=1e-9)
    lo, hi = A.clopper_pearson(10, 10)
    assert hi == 1.0 and lo == pytest.approx(0.025 ** (1 / 10), abs=1e-9)
    ci = A.conditional_delta_ci(11, 3, 50)
    assert ci[0] == pytest.approx(-0.0045, abs=5e-4) and ci[1] == pytest.approx(0.2539, abs=5e-4)
    assert A.conditional_delta_ci(0, 0, 50) is None


def test_holm_and_sample_size():
    h = A.holm({"a": 0.0001, "b": 0.0574, "c": 0.0002, "d": 0.5})
    assert h["a"]["reject"] and h["c"]["reject"] and not h["b"]["reject"] and not h["d"]["reject"]
    assert h["b"]["p_holm"] == pytest.approx(min(1.0, 2 * 0.0574))
    assert A.n_mcnemar_connor(0.15, 0.28) == 96 and A.n_mcnemar_connor(0.15, 0.28, power=0.9) == 127
    assert A.n_mcnemar_connor(0.15, 0.20) == 68
    p = A.sim_power_exact(30, 0.3, 0.0, reps=200)
    assert p == A.sim_power_exact(30, 0.3, 0.0, reps=200) and 0.9 < p <= 1.0
    assert math.isclose(A.similarity("Abc", "abc"), 1.0)
