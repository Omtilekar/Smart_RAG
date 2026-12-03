"""Task 5.1y - reproducible retrieval-options assessment from STORED DEV per-case results (pure offline analysis).

What it does (and does not do):
- Reads ONLY an explicit allowlist of stored files: the 5.1x attempt-2 run (`reports/rag_quality_dev_eval_5_1x_attempt2/`), the
  v3 registry, the frozen reworded questions and the stored 5.1w ablation / paraphrase-probe results. It never runs retrieval,
  never opens LanceDB, never loads a model, never touches the protected TEST split, never uses the network.
- Verifies input SHA-256s (attempt-2 `run_manifest.json.outputs_sha256`, the pinned v3 registry / reworded questions SHAs that
  the run claims, and the 5.1w files' own cross-references), then recomputes per-arm R@5 / R@10 / MRR@10 / MRR@5 for the
  ORIGINAL and REWORDED sets separately, per-template tables, paired bootstrap CIs (20,000 resamples, seed 20261129, plus a
  template-stratified variant), exact McNemar and sign tests, reworded subsets, discordance tables, the power / sample-size
  table, the stored latency aggregates (per-case latency was NOT persisted by the 5.1x runner) and an exposure block per set.
- Writes `reports/rag_quality_retrieval_assessment_5_1y/assessment.json` and `assessment.md`; refuses to overwrite unless --force.
- Cross-checks its numbers against the 5.1y investigation tables (embedded below at their printed precision).

Honesty: every question set here (original, reworded, 5.1w paraphrase probe) is developer-authored by the same model lineage as
the labels and the retrieval code, and all of it is development-exposed. Nothing here is generalization evidence.

The statistic helpers (first_gold_rank ... similarity) are pure and importable (tests/test_5_1y_retrieval_assessment.py).
Run: PYTHONDONTWRITEBYTECODE=1 python scripts/assess_5_1y_retrieval.py [--force] [--out-dir DIR]
"""
from __future__ import annotations

import argparse
import collections
import difflib
import hashlib
import json
import math
import random
import re
import sys
from pathlib import Path
from statistics import NormalDist
from typing import Callable, Iterable, Sequence

sys.dont_write_bytecode = True     # 5.1y: pure analysis, leave no __pycache__ behind

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "reports" / "rag_quality_retrieval_assessment_5_1y"

SEED = 20261129
BOOT_REPS = 20000
POWER_REPS = 4000
KS = (5, 10)
MRR_CUTOFF = 10                    # rr = 1/first rank if rank <= max(KS) = 10 else 0 (src/eval/scoring_5_1w.py)
POWER_DELTA = 0.15                 # target paired dR@10 for the sample-size table
POWER_PSI = (0.20, 0.25, None, 0.35, 0.45)    # None = observed reworded rerank-vs-bm25 discordance
NEAR_COPY_THRESHOLD = 0.70         # 5.1y: descriptive difflib ratio threshold for "near-copy of the probe paraphrase"

# ---------------------------------------------------------------- pinned inputs (5.1y: refuse on any mismatch)
RUN_DIR = "reports/rag_quality_dev_eval_5_1x_attempt2"
RUN_ID = "e5888f92-ac5c-48ba-a28f-943049d7ed8f"
AUTHORIZATION_ID = "task-5.1x-end-to-end-dev-validation-attempt-2"
V3_REGISTRY = "eval_datasets/rag_quality_5_1x/candidate_registry.json"
REWORDED = "eval_datasets/rag_quality_reworded_5_1x/questions.json"
W_DIR = "reports/rag_quality_retrieval_ablation_5_1w"
PINNED_SHA256 = {
    V3_REGISTRY: "e64cb1742c3924372884510279c5dc96498a2a06edb915cde6917e19681479d8",
    REWORDED: "f61b2136679126c4cac0daaf10390769d1006773e5a177e875627d9371e50b2f",
    f"{W_DIR}/ablation_results.json": "141b49238863bebc460855dfbc7ac321040369b04ce36a0c73d4e3a92fc648fb",
    f"{W_DIR}/paraphrase_probe_results.json": "02c51210ad4516169fd93380023d4170720f685bf08cc22884241b2236855faf",
}
ALLOWED_INPUTS = frozenset({
    f"{RUN_DIR}/run_manifest.json", f"{RUN_DIR}/retrieval_results.jsonl", f"{RUN_DIR}/confirmation_results.jsonl",
    f"{RUN_DIR}/contract_results.jsonl", f"{RUN_DIR}/e2e_results.jsonl",
    V3_REGISTRY, REWORDED, f"{W_DIR}/ablation_results.json", f"{W_DIR}/paraphrase_probe_results.json",
    f"{W_DIR}/paraphrase_probe_questions.json", f"{W_DIR}/preregistration.json",
    f"{W_DIR}/preregistration_addendum_paraphrase_veto.json",
})
PURE_SRC_USED = ("src/retrieval/lexical.py", "src/retrieval/query_scope.py", "src/router/understanding.py")

SYSTEMS = ("baseline_dense", "adopted_bm25_clean", "dense_clean", "hybrid_clean", "rerank_hybrid_clean")
SETS = ("original", "reworded")
EMP, VAR = "B_employee_count_template", "B_varied_narrative"
PATTERNS = (EMP, VAR)
BM25, RERANK, DENSE, HYBRID, BASE = "adopted_bm25_clean", "rerank_hybrid_clean", "dense_clean", "hybrid_clean", "baseline_dense"
COMPARE = ((RERANK, BM25), (DENSE, BM25), (HYBRID, BM25), (BASE, BM25), (RERANK, DENSE))
SYNONYM_RE = re.compile(r"\b(headcount|workforce|staff|people|personnel|persons|worked)\b", re.I)
EMPLOYEES_RE = re.compile(r"\bemployees?\b", re.I)


# ================================================================ pure helpers (importable; no I/O)
def first_gold_rank(ranked: Sequence[str], gold_uids: Iterable[str]) -> int | None:
    """1-based rank of the first gold chunk_uid in a ranked list, else None."""
    gold = set(gold_uids)
    for i, uid in enumerate(ranked, 1):
        if uid in gold:
            return i
    return None


def hit_at(rank: int | None, k: int) -> float:
    return 1.0 if rank is not None and rank <= k else 0.0


def rr_at(rank: int | None, cutoff: int = MRR_CUTOFF) -> float:
    return 1.0 / rank if rank is not None and rank <= cutoff else 0.0


def rank_metrics(ranks: Sequence[int | None]) -> dict:
    """R@5 / R@10 / MRR@10 / MRR@5 / hits@10 over one first-gold-rank per question (one evidence group per row => R@k = hit@k)."""
    n = len(ranks)
    if n == 0:
        raise ValueError("empty question list")
    return {"n": n, "R@5": sum(hit_at(r, 5) for r in ranks) / n, "R@10": sum(hit_at(r, 10) for r in ranks) / n,
            "MRR@10": sum(rr_at(r, 10) for r in ranks) / n, "MRR@5": sum(rr_at(r, 5) for r in ranks) / n,
            "hits@10": int(sum(hit_at(r, 10) for r in ranks))}


def paired_bootstrap(diffs: Sequence[float], *, reps: int = BOOT_REPS, seed: int = SEED,
                     strata: Sequence[str] | None = None) -> dict:
    """Percentile 95% CI of the mean paired difference. Resamples questions with replacement (random.Random(seed).randrange);
    with `strata` (aligned with diffs) each stratum is resampled within itself, keeping the mix fixed. The draw order is part of
    the contract (it reproduces the 5.1y investigation numbers exactly): strata in first-appearance order, then positions."""
    d = list(diffs)
    n = len(d)
    rng = random.Random(seed)
    out = []
    if strata is None:
        for _ in range(reps):
            out.append(sum(d[rng.randrange(n)] for _ in d) / n)
    else:
        idx: dict[str, list[int]] = collections.defaultdict(list)
        for i, g in enumerate(strata):
            idx[g].append(i)
        for _ in range(reps):
            tot = 0.0
            for ii in idx.values():
                tot += sum(d[ii[rng.randrange(len(ii))]] for _ in ii)
            out.append(tot / n)
    out.sort()
    return {"diff": sum(d) / n, "ci95": [out[int(0.025 * reps)], out[int(0.975 * reps) - 1]],
            "boot_frac_le_0": sum(1 for x in out if x <= 0) / reps}


def binom_two_sided(b: int, c: int) -> float:
    """Exact two-sided binomial (p=0.5) test on b vs c: the exact McNemar / sign-test p-value."""
    n = b + c
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)


def mcnemar_exact(a_hits: Sequence[bool], b_hits: Sequence[bool]) -> dict:
    a_only = sum(1 for x, y in zip(a_hits, b_hits) if x and not y)
    b_only = sum(1 for x, y in zip(a_hits, b_hits) if y and not x)
    both = sum(1 for x, y in zip(a_hits, b_hits) if x and y)
    return {"a_only": a_only, "b_only": b_only, "both": both, "neither": len(a_hits) - a_only - b_only - both,
            "exact_p_two_sided": binom_two_sided(a_only, b_only)}


def sign_test(a_vals: Sequence[float], b_vals: Sequence[float]) -> dict:
    w = sum(1 for x, y in zip(a_vals, b_vals) if x > y)
    l = sum(1 for x, y in zip(a_vals, b_vals) if x < y)
    return {"wins": w, "losses": l, "ties": len(a_vals) - w - l, "sign_p_two_sided": binom_two_sided(w, l)}


def _binom_cdf(x: int, n: int, p: float) -> float:
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(x + 1))


def clopper_pearson(x: int, n: int, alpha: float = 0.05) -> tuple[float, float]:
    """Exact (Clopper-Pearson) CI for a binomial proportion, by bisection (no scipy)."""
    if n == 0:
        return 0.0, 1.0

    def root_increasing(g, target):          # g increasing in p on [0, 1]
        lo, hi = 0.0, 1.0
        for _ in range(200):
            mid = (lo + hi) / 2
            if g(mid) < target:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2
    # lower: P(X >= x | p) = alpha/2 ; upper: P(X <= x | p) = alpha/2 (P(X <= x) decreases in p)
    lower = 0.0 if x == 0 else root_increasing(lambda p: 1 - _binom_cdf(x - 1, n, p), alpha / 2)
    upper = 1.0 if x == n else root_increasing(lambda p: 1 - _binom_cdf(x, n, p), 1 - alpha / 2)
    return lower, upper


def conditional_delta_ci(a_only: int, b_only: int, n_total: int, alpha: float = 0.05) -> list[float] | None:
    """Approximate exact CI for the paired difference (a_only - b_only)/N: Clopper-Pearson on a_only/(a_only+b_only),
    mapped through d = (2p - 1) * discordant/N with the observed discordance held fixed."""
    m = a_only + b_only
    if m == 0:
        return None
    lo, hi = clopper_pearson(a_only, m, alpha)
    s = m / n_total
    return [(2 * lo - 1) * s, (2 * hi - 1) * s]


def holm(pvals: dict[str, float], alpha: float = 0.05) -> dict:
    """Holm step-down adjustment. Returns {name: {p, p_holm, reject}}."""
    order = sorted(pvals, key=lambda k: pvals[k])
    m = len(order)
    out, running, stop = {}, 0.0, False
    for i, k in enumerate(order):
        adj = min(1.0, (m - i) * pvals[k])
        running = max(running, adj)
        if pvals[k] > alpha / (m - i):
            stop = True
        out[k] = {"p": pvals[k], "p_holm": running, "reject": not stop}
    return out


def n_mcnemar_connor(delta: float, psi: float, alpha: float = 0.05, power: float = 0.8) -> int:
    """Connor (1987) normal-approximation sample size for a paired-proportions (McNemar) difference."""
    z = NormalDist().inv_cdf
    za, zb = z(1 - alpha / 2), z(power)
    return math.ceil((za * math.sqrt(psi) + zb * math.sqrt(psi - delta ** 2)) ** 2 / delta ** 2)


def sim_power_exact(n: int, p10: float, p01: float, *, alpha: float = 0.05, reps: int = POWER_REPS, seed: int = SEED) -> float:
    """Simulated power of the exact two-sided McNemar test (superiority direction only) at n paired questions."""
    rng = random.Random(seed)
    ok = 0
    for _ in range(reps):
        b = c = 0
        for _ in range(n):
            u = rng.random()
            if u < p10:
                b += 1
            elif u < p10 + p01:
                c += 1
        if binom_two_sided(b, c) < alpha and b > c:
            ok += 1
    return ok / reps


def similarity(a: str, b: str) -> float:
    """5.1y probe-overlap similarity: difflib.SequenceMatcher ratio on case-folded text (default autojunk)."""
    return difflib.SequenceMatcher(None, a.lower(), b.lower()).ratio()


# ================================================================ I/O (allowlisted, read-only)
def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _path(rel: str) -> Path:
    if rel not in ALLOWED_INPUTS or "phase_2_4_test" in rel or "artifacts" in rel.split("/"):
        raise PermissionError(f"5.1y: input not on the allowlist: {rel}")
    return ROOT / rel


def _load_json(rel: str):
    return json.loads(_path(rel).read_text(encoding="utf-8"))


class IntegrityError(RuntimeError):
    pass


def verify_inputs() -> dict:
    """Hash checks; raises IntegrityError on any mismatch."""
    man = _load_json(f"{RUN_DIR}/run_manifest.json")
    problems = []
    if man.get("run_id") != RUN_ID or man.get("authorization_id") != AUTHORIZATION_ID:
        problems.append(f"run identity {man.get('run_id')} / {man.get('authorization_id')}")
    outputs = {}
    for name, want in man["outputs_sha256"].items():
        got = _sha(_path(f"{RUN_DIR}/{name}"))
        outputs[name] = {"sha256": got, "matches_run_manifest": got == want}
        if got != want:
            problems.append(f"{name} sha mismatch")
    claimed = man["claims"]["inputs_sha256"]
    inputs = {}
    for rel in (V3_REGISTRY, REWORDED):
        got = _sha(_path(rel))
        inputs[rel] = {"sha256": got, "matches_pin": got == PINNED_SHA256[rel], "matches_run_claims": got == claimed.get(rel)}
        if got != PINNED_SHA256[rel] or got != claimed.get(rel):
            problems.append(f"{rel} sha mismatch")
    w = {}
    for rel in (f"{W_DIR}/ablation_results.json", f"{W_DIR}/paraphrase_probe_results.json"):
        got = _sha(_path(rel))
        w[rel] = {"sha256": got, "matches_pin": got == PINNED_SHA256[rel]}
        if got != PINNED_SHA256[rel]:
            problems.append(f"{rel} sha mismatch")
    pp = _load_json(f"{W_DIR}/paraphrase_probe_results.json")
    abl = _load_json(f"{W_DIR}/ablation_results.json")
    xref = {f"{W_DIR}/paraphrase_probe_questions.json": pp["questions_sha256"],
            f"{W_DIR}/preregistration_addendum_paraphrase_veto.json": pp["addendum_sha256"],
            f"{W_DIR}/preregistration.json": abl["preregistration_sha256"]}
    for rel, want in xref.items():
        got = _sha(_path(rel))
        w[rel] = {"sha256": got, "matches_cross_reference": got == want}
        if got != want:
            problems.append(f"{rel} sha mismatch vs its 5.1w cross-reference")
    impl = man["claims"].get("implementation_sha256", {})
    pure_src = {rel: {"sha256": _sha(ROOT / rel), "matches_run_claims": _sha(ROOT / rel) == impl.get(rel)} for rel in PURE_SRC_USED}
    if problems:
        raise IntegrityError("; ".join(problems))
    return {"run_id": RUN_ID, "authorization_id": AUTHORIZATION_ID,
            "run_manifest_sha256": _sha(_path(f"{RUN_DIR}/run_manifest.json")), "run_outputs": outputs,
            "inputs": inputs, "inputs_5_1w": w,
            "pure_src_functions_used_for_lexical_overlap_only": pure_src,
            "protected_test_opened": False, "lancedb_opened": False, "retrieval_run": False, "models_loaded": False,
            "network": False}


# ================================================================ analysis
def _subset_stats(R, qs, qids, a, b, *, strata=None) -> dict:
    A, B = R[(qs, a)], R[(qs, b)]
    h10 = lambda r: hit_at(r, 10)
    h5 = lambda r: hit_at(r, 5)
    rr = lambda r: rr_at(r, 10)
    diff = lambda fn: [fn(A[q]) - fn(B[q]) for q in qids]
    st = {"n": len(qids), "R@10": paired_bootstrap(diff(h10)), "R@5": paired_bootstrap(diff(h5)), "MRR@10": paired_bootstrap(diff(rr))}
    if strata is not None:
        lab = [strata[q] for q in qids]
        st["R@10_stratified"] = paired_bootstrap(diff(h10), strata=lab)
        st["MRR@10_stratified"] = paired_bootstrap(diff(rr), strata=lab)
    st["mcnemar_hit10"] = mcnemar_exact([bool(h10(A[q])) for q in qids], [bool(h10(B[q])) for q in qids])
    st["mcnemar_hit5"] = mcnemar_exact([bool(h5(A[q])) for q in qids], [bool(h5(B[q])) for q in qids])
    st["sign_rr"] = sign_test([rr(A[q]) for q in qids], [rr(B[q]) for q in qids])
    m = st["mcnemar_hit10"]
    st["R@10_conditional_exact_ci95"] = conditional_delta_ci(m["a_only"], m["b_only"], len(qids))
    return st


def _lexical_overlap_fn():
    """Pure src functions (tokenize / scope_cleaned_query / company_name_variants); approximate cleaned query using the registry
    company_name only. Returns None if unavailable (another agent may be editing them) - the rest of the assessment is unaffected."""
    try:
        sys.path.insert(0, str(ROOT))
        from src.retrieval.lexical import tokenize
        from src.retrieval.query_scope import company_name_variants, scope_cleaned_query
    except Exception as exc:          # pragma: no cover - environment dependent
        return None, f"{type(exc).__name__}: {exc}"

    def overlap(row: dict, text: str):
        clean = scope_cleaned_query(text, company_name_keys=company_name_variants([row["company_name"]]),
                                    cik_filtered=True, fiscal_year_filtered=True)
        qt = set(tokenize(clean))
        gold = set()
        for s in row["gold_evidence_spans"]:
            gold |= set(tokenize(s["quoted_text"]))
        return clean, sorted(qt & gold), len(qt)
    return overlap, None


def analyse() -> dict:
    integrity = verify_inputs()
    man = _load_json(f"{RUN_DIR}/run_manifest.json")
    recs = [json.loads(l) for l in _path(f"{RUN_DIR}/retrieval_results.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    v3 = {r["question_id"]: r for r in _load_json(V3_REGISTRY)["rows"]
          if r["eligibility_status"] == "AUTOMATED_DEV_ELIGIBLE" and r["expected_behavior"] == "ANSWER_NARRATIVE"}
    rw_doc = _load_json(REWORDED)
    reworded = {r["source"]: r["question"] for r in rw_doc["rows"]}
    groups = collections.Counter(len({s["evidence_group_id"] for s in r["gold_evidence_spans"]}) for r in v3.values())
    if set(groups) != {1}:
        raise IntegrityError(f"5.1y assumes one evidence group per row (R@k = hit@k); got {dict(groups)}")

    # ---- 1. independent first ranks from the stored 10-item ranked lists, checked against stored v3_v2.first_ranks
    R: dict[tuple[str, str], dict[str, int | None]] = {}
    mism, arm_counts = [], collections.Counter()
    latency_keys = sorted({k for rec in recs for k in rec if "lat" in k.lower()}
                          | {k for rec in recs for d in rec["systems"].values() for k in d if "lat" in k.lower()})
    for rec in recs:
        q = rec["question_id"]
        arm_counts[rec["question_set"]] += 1
        for s in SYSTEMS:
            d = rec["systems"][s]
            if len(d["ranked"]) != 10:
                raise IntegrityError(f"{q} {s}: ranked list length {len(d['ranked'])}")
            fr = first_gold_rank(d["ranked"], (sp["chunk_uid"] for sp in v3[q]["gold_evidence_spans"]))
            if fr != d["v3_v2"]["first_ranks"][0]:
                mism.append([rec["question_set"], s, q, fr, d["v3_v2"]["first_ranks"][0]])
            R.setdefault((rec["question_set"], s), {})[q] = fr
    pattern = {rec["question_id"]: rec["pattern"] for rec in recs}
    QIDS = sorted(v3)
    for qs in SETS:
        for s in SYSTEMS:
            if sorted(R[(qs, s)]) != QIDS:
                raise IntegrityError(f"{qs}/{s}: question ids differ from the v3 DEV narrative rows")
    by_pat = {p: [q for q in QIDS if pattern[q] == p] for p in PATTERNS}

    # ---- 2. per-arm and per-template tables (+ stored values)
    per_arm, per_template, latency = {}, {}, {}
    for qs in SETS:
        per_arm[qs], per_template[qs] = {}, {}
        for s in SYSTEMS:
            m = rank_metrics([R[(qs, s)][q] for q in QIDS])
            stored = man["summary"][f"retrieval_{qs}"][s]
            ov = stored["v3_labels_v2_rules"]["overall"]
            m["errors"] = stored["errors"]
            m["stored"] = {"R@5": ov["recall@5"]["value"], "R@10": ov["recall@10"]["value"], "MRR@10": ov["mrr"]["value"]}
            m["matches_stored"] = all(abs(m[k] - v) < 1e-12 for k, v in m["stored"].items())
            per_arm[qs][s] = m
            per_template[qs][s] = {}
            for p in PATTERNS:
                pm = rank_metrics([R[(qs, s)][q] for q in by_pat[p]])
                sp = stored["v3_labels_v2_rules"]["by_pattern"][p]
                pm["stored"] = {"R@5": sp["recall@5"]["value"], "R@10": sp["recall@10"]["value"], "MRR@10": sp["mrr"]["value"]}
                pm["matches_stored"] = all(abs(pm[k] - v) < 1e-12 for k, v in pm["stored"].items())
                per_template[qs][s][p] = pm
            lat = man["summary"]["latency"][f"{qs}:{s}"]
            latency[f"{qs}:{s}"] = {k: lat[k] for k in ("n", "p50_s", "p95_s", "max_s")}
    lat_block = {
        "per_case_latency_persisted": False,
        "note": ("Stored aggregates only. The 5.1x runner appended per-case timings in memory and persisted only pct() aggregates "
                 "(scripts/run_5_1x_local_dev.py); p50/p95/max cannot be independently recomputed. Each arm's time covers its "
                 "full variants.run call (rerank = encode + slice + BM25 + RRF + cross-encoder on 50 pairs)."),
        "latency_like_keys_in_per_case_records": latency_keys,
        "aggregates": latency,
        "rerank_minus_bm25": {qs: {k: latency[f"{qs}:{RERANK}"][k] - latency[f"{qs}:{BM25}"][k] for k in ("p50_s", "p95_s", "max_s")}
                              for qs in SETS},
    }

    # ---- 3. paired statistics per set x subset x comparison
    subsets = {"all": QIDS, "employee_template": by_pat[EMP], "varied": by_pat[VAR]}
    paired = {}
    for qs in SETS:
        paired[qs] = {}
        for sub, qids in subsets.items():
            paired[qs][sub] = {f"{a}-{b}": _subset_stats(R, qs, qids, a, b, strata=pattern if sub == "all" else None)
                               for a, b in COMPARE}

    # pooled original + reworded: cluster bootstrap by qid (= company/filing; each carries both its rows)
    def cluster(a, b, fn):
        per = [sum(fn(R[(qs, a)][q]) - fn(R[(qs, b)][q]) for qs in SETS) for q in QIDS]
        bs = paired_bootstrap(per)
        return {"diff": bs["diff"] / 2, "ci95": [x / 2 for x in bs["ci95"]]}
    pooled = {f"{a}-{b}": {"R@10": cluster(a, b, lambda r: hit_at(r, 10)), "MRR@10": cluster(a, b, rr_at)} for a, b in COMPARE[:3]}

    # multiplicity: reworded family {rerank, dense, hybrid, baseline} vs bm25 x {McNemar@10, sign test on RR}
    fam = {}
    for a, _ in COMPARE[:4]:
        st = paired["reworded"]["all"][f"{a}-{BM25}"]
        fam[f"{a}-{BM25}|mcnemar_hit10"] = st["mcnemar_hit10"]["exact_p_two_sided"]
        fam[f"{a}-{BM25}|sign_rr"] = st["sign_rr"]["sign_p_two_sided"]
    holm_block = {"family": "reworded, all 50: {rerank, dense_clean, hybrid, baseline} - bm25 x {McNemar@10, sign test on RR}; "
                            "none pre-registered (the 5.1w pre-registration covered only original wording vs dense_raw)",
                  "alpha": 0.05, "tests": holm(fam)}

    # ---- 4. reworded subsets (authoring rule, probe exposure)
    pp = _load_json(f"{W_DIR}/paraphrase_probe_results.json")
    pq = {r["source"]: r["question"] for r in _load_json(f"{W_DIR}/paraphrase_probe_questions.json")["rows"]}
    probe_src = {r["source"] for r in pp["rows"]}
    if probe_src != set(pq):
        raise IntegrityError("probe questions and probe results cover different source rows")
    sim_rows = []
    for q in QIDS:
        best_other = max(((similarity(reworded[q], pq[o]), o) for o in pq if o != q), default=(0.0, None))
        same = similarity(reworded[q], pq[q]) if q in pq else None
        sim_rows.append({"qid": q, "pattern": pattern[q], "probe_derived": q in probe_src, "same_source_similarity": same,
                         "best_other_source_similarity": best_other[0], "best_other_source": best_other[1],
                         "near_copy": same is not None and same >= NEAR_COPY_THRESHOLD})
    in_sims = [r["same_source_similarity"] for r in sim_rows if r["probe_derived"]]
    out_best = [max(r["best_other_source_similarity"], 0.0) for r in sim_rows if not r["probe_derived"]]
    probe_ident = {
        "rule": ("PROBE-DERIVED = the reworded row's source question_id is one of the 20 source rows of the 5.1w paraphrase probe "
                 "(reports/rag_quality_retrieval_ablation_5_1w/paraphrase_probe_questions.json). Each probe paraphrase was written "
                 "for exactly that source row (same filing, same gold) and its per-arm results were known before the reworded set "
                 "was authored, so the reworded row for the same source is a second exposure of an already-scored paraphrase. "
                 "This is the rule the investigation's assess_subsets.py applied (source-id membership; no similarity threshold)."),
        "similarity_metric": "difflib.SequenceMatcher(None, a.lower(), b.lower()).ratio() (default autojunk); descriptive only",
        "near_copy_threshold": NEAR_COPY_THRESHOLD,
        "near_copy_rule": f"probe-derived AND same-source similarity >= {NEAR_COPY_THRESHOLD}",
        "similarity_alone_separates_membership": bool(in_sims) and min(in_sims) > max(out_best),
        "probe_derived_rows_with_low_text_similarity_lt_0_5": [r["qid"] for r in sim_rows if r["probe_derived"] and r["same_source_similarity"] < 0.5],
        "min_same_source_similarity_in_probe": min(in_sims) if in_sims else None,
        "max_best_any_probe_similarity_outside_probe": max(out_best) if out_best else None,
        "why_no_similarity_threshold_for_membership": (
            "Template rows share most of their wording, so a non-probe template row can be closer to some other row's probe "
            "paraphrase than a genuinely derived row is to its own (see min/max above); membership is therefore decided by the "
            "shared source id, and the difflib ratio only grades how close the copy is."),
        "rows": sim_rows,
    }
    emp_rw = by_pat[EMP]
    rw_subsets = {
        "reworded_employee_synonym_wording": [q for q in emp_rw if SYNONYM_RE.search(reworded[q]) and not EMPLOYEES_RE.search(reworded[q])],
        "reworded_employee_employees_wording": [q for q in emp_rw if EMPLOYEES_RE.search(reworded[q])],
        "reworded_varied": by_pat[VAR],
        "reworded_probe_derived": [q for q in QIDS if q in probe_src],
        "reworded_not_probe_derived": [q for q in QIDS if q not in probe_src],
        "reworded_probe_near_copy": [r["qid"] for r in sim_rows if r["near_copy"]],
    }
    # authoring rule cross-check: odd-numbered EMP source rows were meant to use a synonym
    num = lambda q: int(re.search(r"(\d+)$", q).group(1))
    syn_set = set(rw_subsets["reworded_employee_synonym_wording"])
    by_ordinal = [q for i, q in enumerate(emp_rw, 1) if i % 2 == 1]
    by_qid_num = [q for q in emp_rw if num(q) % 2 == 1]
    subset_rule_check = {
        "employee_rows_unclassified_by_regex": [q for q in emp_rw if q not in syn_set and not EMPLOYEES_RE.search(reworded[q])],
        "synonym_regex_equals_odd_ordinal_within_employee_rows": syn_set == set(by_ordinal),
        "synonym_regex_equals_odd_qid_number": syn_set == set(by_qid_num),
    }
    subset_stats = {}
    for name, qids in rw_subsets.items():
        row = {"n": len(qids), "qids": qids}
        if qids:
            for s in SYSTEMS:
                row[s] = rank_metrics([R[("reworded", s)][q] for q in qids])
            row[f"{RERANK}-{BM25}"] = _subset_stats(R, "reworded", qids, RERANK, BM25)
            row[f"{DENSE}-{BM25}"] = _subset_stats(R, "reworded", qids, DENSE, BM25)
        subset_stats[name] = row

    # ---- 5. discordance tables
    abl = _load_json(f"{W_DIR}/ablation_results.json")
    deep = {r["question_id"]: {v: r["variants"][v]["best_gold_rank_in_slice"]
                               for v in ("bm25_clean", "hybrid_clean", "rerank_hybrid_clean", "rerank_dense_clean", "dense_clean")}
            | {"slice_size": r["slice_size"]} for r in abl["rows"]}
    overlap, overlap_err = _lexical_overlap_fn()
    discord = {"hit10_discordant_qids": {}, "rerank_vs_bm25_detail": {}}
    for qs in SETS:
        discord["hit10_discordant_qids"][qs] = {
            f"{a}-{b}": {"a_only": [q for q in QIDS if R[(qs, a)][q] and not R[(qs, b)][q]],
                         "b_only": [q for q in QIDS if R[(qs, b)][q] and not R[(qs, a)][q]]} for a, b in COMPARE}
        rows = []
        for q in QIDS:
            fb, fr = R[(qs, BM25)][q], R[(qs, RERANK)][q]
            if bool(fb) == bool(fr):
                continue
            text = v3[q]["question_text"] if qs == "original" else reworded[q]
            row = {"qid": q, "pattern": pattern[q], "winner": "rerank" if fr else "bm25", "ranks_top10": {s: R[(qs, s)][q] for s in SYSTEMS},
                   "deep_ranks_5_1w_original_wording_v2_labels": deep.get(q), "question": text}
            if overlap:
                clean, ov, nq = overlap(v3[q], text)
                row.update({"approx_clean_query": clean, "clean_tokens": nq, "overlap_with_gold_quote": ov})
            rows.append(row)
        discord["rerank_vs_bm25_detail"][qs] = rows
    overlap_summary = None
    if overlap:
        overlap_summary = {}
        for qs in SETS:
            hit, miss = [], []
            for q in QIDS:
                _, ov, _ = overlap(v3[q], v3[q]["question_text"] if qs == "original" else reworded[q])
                (hit if R[(qs, BM25)][q] else miss).append(len(ov))
            overlap_summary[qs] = {"bm25_hit_mean_overlap": sum(hit) / max(1, len(hit)), "n_hit": len(hit),
                                   "bm25_miss_mean_overlap": sum(miss) / max(1, len(miss)), "n_miss": len(miss)}

    # ---- 6. power / sample size for +0.15 paired dR@10
    obs = paired["reworded"]["all"][f"{RERANK}-{BM25}"]["mcnemar_hit10"]
    psi_obs = (obs["a_only"] + obs["b_only"]) / len(QIDS)
    power = {"delta": POWER_DELTA, "alpha_two_sided": 0.05, "method": "Connor (1987) normal approximation; exact-McNemar power by "
             f"simulation ({POWER_REPS} reps, seed {SEED}, superiority direction); p10 = (psi + delta)/2, p01 = (psi - delta)/2",
             "observed_psi_reworded_rerank_vs_bm25": psi_obs, "rows": []}
    for psi in POWER_PSI:
        observed = psi is None
        psi = psi_obs if observed else psi
        p10, p01 = (psi + POWER_DELTA) / 2, (psi - POWER_DELTA) / 2
        n80 = n_mcnemar_connor(POWER_DELTA, psi)
        power["rows"].append({"psi": psi, "observed": observed, "p10": p10, "p01": p01, "n_80pct": n80,
                              "n_90pct": n_mcnemar_connor(POWER_DELTA, psi, power=0.9),
                              "sim_exact_power_at_n_80pct": sim_power_exact(n80, p10, p01),
                              "sim_exact_power_at_n50": sim_power_exact(len(QIDS), p10, p01)})

    # ---- 7. supplementary 5.1w stored arms (original wording, 5.1w v2 labels; differs from v3 only in B-041) + probe
    abl_summary = {}
    for v in abl["variants"]:
        f = [r["variants"][v]["v2"] for r in abl["rows"]]
        abl_summary[v] = {"n": len(f), "R@5": sum(x["recall@5"] for x in f) / len(f), "R@10": sum(x["recall@10"] for x in f) / len(f),
                          "MRR@10": sum(x["rr"] for x in f) / len(f)}
    pp_R = {v: {r["source"]: r["variants"][v]["first_rank"] for r in pp["rows"]} for v in pp["rows"][0]["variants"]}
    pp_q = sorted(probe_src)
    pp_metrics = {v: rank_metrics([pp_R[v][q] for q in pp_q]) for v in pp_R}
    pp_stats = {}
    for a in ("rerank_hybrid_clean", "rerank_dense_clean", "dense_clean", "hybrid_clean"):
        A, B = pp_R[a], pp_R["bm25_clean"]
        pp_stats[f"{a}-bm25_clean"] = {
            "R@10": paired_bootstrap([hit_at(A[q], 10) - hit_at(B[q], 10) for q in pp_q]),
            "MRR@10": paired_bootstrap([rr_at(A[q]) - rr_at(B[q]) for q in pp_q]),
            "mcnemar_hit10": mcnemar_exact([bool(A[q]) for q in pp_q], [bool(B[q]) for q in pp_q])}

    # ---- 8. exposure per set
    prereg = _load_json(f"{W_DIR}/preregistration.json")
    addendum = _load_json(f"{W_DIR}/preregistration_addendum_paraphrase_veto.json")
    n_probe_rw = len(rw_subsets["reworded_probe_derived"])
    exposure = {
        "original": {
            "n": len(QIDS), "n_distinct_cik": len({v3[q]["cik"] for q in QIDS}),
            "authorship": "developer-authored (same model lineage as labels and retrieval code); drafted from the gold passages",
            "gold_derived_note_5_1w_addendum": addendum.get("why"),
            "overfitting_disclosure_5_1w_preregistration": prereg.get("overfitting_disclosure"),
            "selection_exposure": "all 5.1w variants and fixed parameters were chosen from the 5.1v diagnosis on these rows; bm25_clean was then selected on them (5.1w ablation)",
            "template_share": {p: len(by_pat[p]) for p in PATTERNS},
            "status": "FULLY DEVELOPMENT-EXPOSED; lexically biased toward BM25",
        },
        "reworded": {
            "n": len(reworded), "sha256": integrity["inputs"][REWORDED]["sha256"], "file_status": rw_doc.get("status"),
            "authoring_rules": rw_doc.get("authoring_rules"),
            "authorship": "developer-authored by the same lineage, gold-aware, written knowing the 5.1w finding that BM25 benefits from gold wording; frozen and hashed before any 5.1x run",
            "design_bias": "authoring rules deliberately avoid gold-passage phrases and force synonyms on half the employee-template rows: built to stress BM25, not to sample real user wording",
            "probe_derived_rows": n_probe_rw, "probe_near_copy_rows": len(rw_subsets["reworded_probe_near_copy"]),
            "probe_derived_by_pattern": {p: sum(1 for q in rw_subsets["reworded_probe_derived"] if pattern[q] == p) for p in PATTERNS},
            "status": f"DEVELOPMENT-EXPOSED; {n_probe_rw}/{len(reworded)} rows are second exposures of already-scored 5.1w probe paraphrases",
        },
        "paraphrase_probe_5_1w": {
            "n": len(pp_q), "sha256": integrity["inputs_5_1w"][f"{W_DIR}/paraphrase_probe_questions.json"]["sha256"],
            "description": addendum.get("probe"), "status": "same lineage, written after the main 5.1w ablation, used as a veto: EXPOSED",
        },
        "human_written_held_out_narrative_questions": 0,
        "conclusion": "No set here is held out or independent of the developer; none of these results is generalization evidence.",
    }

    # cross-arm presence (for the record): no BM25 -> cross-encoder arm exists in stored evidence
    arms_note = {"arms_in_5_1x_attempt2": list(SYSTEMS), "arms_in_5_1w_ablation": list(abl["variants"]),
                 "arms_in_5_1w_probe": sorted(pp_R), "rerank_over_bm25_candidates_arm_present": False,
                 "why_not_reconstructible": "only the top-10 of each arm and no cross-encoder scores were stored"}

    return {
        "task": "5.1y", "label": "LOCAL DEV - STORED-RESULT RE-ANALYSIS (no retrieval run)",
        "honesty": ("Every set analysed here is developer-authored by the same model lineage as the labels and retrieval code, and "
                    "development-exposed. These are DEV diagnostics, not generalization evidence. No comparison was pre-registered "
                    "except the 5.1w original-wording vs dense_raw rule."),
        "integrity": integrity,
        "method": {"first_rank": "first rank of any v3 gold_evidence_spans[*].chunk_uid in the stored 10-item ranked list",
                   "evidence_groups_per_row": dict(groups), "mrr_cutoff": MRR_CUTOFF, "bootstrap_reps": BOOT_REPS, "seed": SEED,
                   "bootstrap": "paired percentile 95% CI over questions; stratified variant resamples within template",
                   "mcnemar": "exact two-sided binomial on discordant hit@k pairs", "sign_test": "exact two-sided on per-question RR",
                   "pooled": "cluster bootstrap over the 50 qids (one filing/company each), each carrying its original and reworded rows",
                   "records_per_set": dict(arm_counts)},
        "first_rank_mismatches_vs_stored": mism,
        "arms": arms_note,
        "per_arm": per_arm, "per_template": per_template, "latency": lat_block,
        "paired": paired, "pooled_cluster_bootstrap": pooled, "holm_reworded_family": holm_block,
        "probe_identification": probe_ident, "reworded_subset_rule_check": subset_rule_check, "reworded_subsets": subset_stats,
        "discordance": discord, "lexical_overlap_summary": overlap_summary, "lexical_overlap_error": overlap_err,
        "power": power, "exposure": exposure,
        "supplementary_5_1w": {"ablation_original_wording_v2_labels": abl_summary, "paraphrase_probe_metrics": pp_metrics,
                               "paraphrase_probe_paired_vs_bm25": pp_stats},
    }


# ================================================================ cross-check vs the 5.1y investigation tables (printed precision)
def _expected() -> list[tuple[str, tuple, str]]:
    E: list[tuple[str, tuple, str]] = []
    A = {("original", BASE): "0.200 0.300 0.138 0.123 15 0.067 0.107 0.118", ("original", BM25): "0.900 0.960 0.732 0.723 48 0.079 0.116 0.124",
         ("original", DENSE): "0.520 0.540 0.377 0.374 27 0.048 0.093 0.099", ("original", HYBRID): "0.640 0.840 0.553 0.527 42 0.078 0.120 0.135",
         ("original", RERANK): "0.880 0.880 0.755 0.755 44 0.166 0.208 0.213", ("reworded", BASE): "0.080 0.260 0.067 0.045 13 0.054 0.096 0.099",
         ("reworded", BM25): "0.460 0.580 0.315 0.299 29 0.075 0.124 0.134", ("reworded", DENSE): "0.420 0.560 0.353 0.334 28 0.048 0.095 0.097",
         ("reworded", HYBRID): "0.580 0.660 0.399 0.388 33 0.073 0.118 0.126", ("reworded", RERANK): "0.660 0.740 0.577 0.567 37 0.164 0.213 0.219"}
    for (qs, s), v in A.items():
        r5, r10, m10, m5, h, p50, p95, mx = v.split()
        for key, val in (("R@5", r5), ("R@10", r10), ("MRR@10", m10), ("MRR@5", m5), ("hits@10", h)):
            E.append((f"A {qs} {s} {key}", ("per_arm", qs, s, key), val))
        for key, val in (("p50_s", p50), ("p95_s", p95), ("max_s", mx)):
            E.append((f"A {qs} {s} {key}", ("latency", "aggregates", f"{qs}:{s}", key), val))
    Bt = {("original", BASE): "0.079 0.158 0.077 0.583 0.750 0.331", ("original", BM25): "0.868 0.947 0.648 1.000 1.000 1.000",
          ("original", DENSE): "0.421 0.421 0.281 0.833 0.917 0.680", ("original", HYBRID): "0.553 0.789 0.447 0.917 1.000 0.889",
          ("original", RERANK): "0.842 0.842 0.677 1.000 1.000 1.000", ("reworded", BASE): "0.053 0.237 0.056 0.167 0.333 0.101",
          ("reworded", BM25): "0.500 0.579 0.319 0.333 0.583 0.302", ("reworded", DENSE): "0.395 0.526 0.332 0.500 0.667 0.418",
          ("reworded", HYBRID): "0.579 0.658 0.409 0.583 0.667 0.367", ("reworded", RERANK): "0.632 0.711 0.567 0.750 0.833 0.609"}
    for (qs, s), v in Bt.items():
        vals = v.split()
        for i, p in enumerate(PATTERNS):
            for j, key in enumerate(("R@5", "R@10", "MRR@10")):
                E.append((f"B {qs} {s} {p} {key}", ("per_template", qs, s, p, key), vals[3 * i + j]))
    # Table C: set, a, b -> dR10 lo hi | dMRR lo hi | dR5 [lo hi] | mcn10 a b [p] | mcn5 a b [p] | sign w l t [p] | strat (R10 lo hi MRR lo hi)
    C = [("original", RERANK, BM25, "-0.080 -0.200 +0.020", "+0.022 -0.108 +0.152", "-0.020 -0.140 +0.100", "2 6 0.289", "5 6 1.0", "13 11 26 0.839", "-0.18 +0.02 -0.106 +0.152"),
         ("original", DENSE, BM25, "-0.420 -0.560 -0.280", "-0.355 -0.467 -0.248", "-0.380 -0.52 -0.24", "0 21 <1e-5", "1 20 <1e-4", "2 31 17 <1e-6", "-0.54 -0.30 -0.466 -0.246"),
         ("original", HYBRID, BM25, "-0.120 -0.220 -0.040", "-0.179 -0.284 -0.077", "-0.260 -0.40 -0.12", "0 6 0.031", "2 15 0.002", "6 20 24 0.009", ""),
         ("original", BASE, BM25, "-0.660 -0.78 -0.52", "-0.594 -0.704 -0.484", "-0.700", "0 33", "0 35", "1 43 6", ""),
         ("original", RERANK, DENSE, "+0.340 +0.22 +0.48", "+0.378 +0.246 +0.509", "+0.360", "17 0", "18 0", "28 3 19", ""),
         ("reworded", RERANK, BM25, "+0.160 +0.020 +0.300", "+0.262 +0.110 +0.408", "+0.200 +0.040 +0.360", "11 3 0.0574", "15 5 0.0414", "28 6 16 0.0002", "+0.02 +0.30 +0.110 +0.408"),
         ("reworded", DENSE, BM25, "-0.020 -0.180 +0.140", "+0.038 -0.096 +0.168", "-0.040 -0.20 +0.12", "7 8 1.0", "7 9 0.80", "16 14 20 0.856", "-0.18 +0.14 -0.093 +0.168"),
         ("reworded", HYBRID, BM25, "+0.080 -0.060 +0.220", "+0.084 -0.027 +0.192", "+0.120 -0.02 +0.26", "8 4 0.388", "10 4 0.18", "20 10 20 0.099", ""),
         ("reworded", BASE, BM25, "-0.320 -0.48 -0.14", "-0.248 -0.366 -0.133", "-0.380", "4 20 0.0015", "2 21", "5 28 17", ""),
         ("reworded", RERANK, DENSE, "+0.180 +0.04 +0.32", "+0.224 +0.082 +0.363", "+0.240", "12 3 0.035", "16 4 0.012", "25 5 20 0.0003", "")]
    for qs, a, b, r10, mrr, r5, m10, m5, sg, strat in C:
        base = ("paired", qs, "all", f"{a}-{b}")
        tag = f"C {qs} {a}-{b}"
        for metric, spec in (("R@10", r10), ("MRR@10", mrr), ("R@5", r5)):
            v = spec.split()
            E.append((f"{tag} d{metric}", base + (metric, "diff"), v[0]))
            if len(v) == 3:
                E.append((f"{tag} d{metric} lo", base + (metric, "ci95", 0), v[1]))
                E.append((f"{tag} d{metric} hi", base + (metric, "ci95", 1), v[2]))
        for name, spec in (("mcnemar_hit10", m10), ("mcnemar_hit5", m5)):
            v = spec.split()
            E.append((f"{tag} {name} a_only", base + (name, "a_only"), v[0]))
            E.append((f"{tag} {name} b_only", base + (name, "b_only"), v[1]))
            if len(v) == 3:
                E.append((f"{tag} {name} p", base + (name, "exact_p_two_sided"), v[2]))
        v = sg.split()
        for i, key in enumerate(("wins", "losses", "ties")):
            E.append((f"{tag} sign {key}", base + ("sign_rr", key), v[i]))
        if len(v) == 4:
            E.append((f"{tag} sign p", base + ("sign_rr", "sign_p_two_sided"), v[3]))
        if strat:
            v = strat.split()
            E += [(f"{tag} strat R10 lo", base + ("R@10_stratified", "ci95", 0), v[0]), (f"{tag} strat R10 hi", base + ("R@10_stratified", "ci95", 1), v[1]),
                  (f"{tag} strat MRR lo", base + ("MRR@10_stratified", "ci95", 0), v[2]), (f"{tag} strat MRR hi", base + ("MRR@10_stratified", "ci95", 1), v[3])]
    E += [("C conditional exact CI reworded rerank-bm25 lo", ("paired", "reworded", "all", f"{RERANK}-{BM25}", "R@10_conditional_exact_ci95", 0), "-0.004"),
          ("C conditional exact CI reworded rerank-bm25 hi", ("paired", "reworded", "all", f"{RERANK}-{BM25}", "R@10_conditional_exact_ci95", 1), "+0.254"),
          ("C conditional exact CI original rerank-bm25 lo", ("paired", "original", "all", f"{RERANK}-{BM25}", "R@10_conditional_exact_ci95", 0), "-0.150"),
          ("C conditional exact CI original rerank-bm25 hi", ("paired", "original", "all", f"{RERANK}-{BM25}", "R@10_conditional_exact_ci95", 1), "+0.048")]
    P = {(RERANK, BM25): "+0.040 -0.07 +0.14 +0.142 +0.024 +0.258", (DENSE, BM25): "-0.220 -0.34 -0.10 -0.159 -0.268 -0.050",
         (HYBRID, BM25): "-0.020 -0.11 +0.07 -0.047 -0.145 +0.047"}
    for (a, b), spec in P.items():
        v = spec.split()
        for i, m in enumerate(("R@10", "MRR@10")):
            k = ("pooled_cluster_bootstrap", f"{a}-{b}", m)
            E += [(f"pooled {a}-{b} {m}", k + ("diff",), v[3 * i]), (f"pooled {a}-{b} {m} lo", k + ("ci95", 0), v[3 * i + 1]),
                  (f"pooled {a}-{b} {m} hi", k + ("ci95", 1), v[3 * i + 2])]
    # Table D: per template rerank-bm25 / dense-bm25
    D = [("original", "employee_template", RERANK, "-0.105 -0.237 +0.026", "+0.030 -0.142 +0.202", "2 6 0.289"),
         ("original", "employee_template", DENSE, "-0.526 -0.684 -0.368", "-0.366 -0.495 -0.241", "0 20"),
         ("original", "varied", RERANK, "0.000 0 0", "0.000", "0 0"),
         ("original", "varied", DENSE, "-0.083 -0.25 0", "-0.320 -0.554 -0.108", "0 1"),
         ("reworded", "employee_template", RERANK, "+0.132 -0.026 +0.289", "+0.248 +0.058 +0.427", "8 3 0.227"),
         ("reworded", "employee_template", DENSE, "-0.053 -0.237 +0.132", "+0.013 -0.146 +0.167", "5 7 0.774"),
         ("reworded", "varied", RERANK, "+0.250 0.000 +0.500", "+0.307 +0.107 +0.534", "3 0 0.25"),
         ("reworded", "varied", DENSE, "+0.083 -0.167 +0.333", "+0.116 -0.118 +0.354", "2 1")]
    for qs, sub, a, r10, mrr, mc in D:
        base = ("paired", qs, sub, f"{a}-{BM25}")
        tag = f"D {qs} {sub} {a}-bm25"
        for metric, spec in (("R@10", r10), ("MRR@10", mrr)):
            v = spec.split()
            E.append((f"{tag} d{metric}", base + (metric, "diff"), v[0]))
            if len(v) == 3:
                E += [(f"{tag} d{metric} lo", base + (metric, "ci95", 0), v[1]), (f"{tag} d{metric} hi", base + (metric, "ci95", 1), v[2])]
        v = mc.split()
        E += [(f"{tag} mcn a_only", base + ("mcnemar_hit10", "a_only"), v[0]), (f"{tag} mcn b_only", base + ("mcnemar_hit10", "b_only"), v[1])]
        if len(v) == 3:
            E.append((f"{tag} mcn p", base + ("mcnemar_hit10", "exact_p_two_sided"), v[2]))
    # Table E: reworded subsets: n | bm25 R10 MRR | rerank R10 MRR | dense R10 | dR10 lo hi | dMRR lo hi | mcn a b [p]
    T = {"reworded_employee_synonym_wording": "19 0.263 0.129 0.526 0.338 0.474 +0.263 0 +0.526 +0.209 -0.007 +0.419 6 1 0.125",
         "reworded_employee_employees_wording": "19 0.895 0.509 0.895 0.795 0.579 0.000 -0.211 +0.211 +0.286 -0.026 +0.573 2 2 1.0",
         "reworded_varied": "12 0.583 0.302 0.833 0.609 0.667 +0.250 0 +0.5 +0.307 +0.107 +0.534 3 0",
         "reworded_probe_derived": "20 0.50 0.273 0.70 0.532 0.55 +0.20 0 +0.45 +0.259 +0.051 +0.46 5 1 0.219",
         "reworded_not_probe_derived": "30 0.633 0.343 0.767 0.606 0.567 +0.133 -0.033 +0.30 +0.264 +0.048 +0.463 6 2 0.289"}
    for name, spec in T.items():
        v = spec.split()
        b = ("reworded_subsets", name)
        st = b + (f"{RERANK}-{BM25}",)
        E += [(f"E {name} n", b + ("n",), v[0]), (f"E {name} bm25 R10", b + (BM25, "R@10"), v[1]), (f"E {name} bm25 MRR", b + (BM25, "MRR@10"), v[2]),
              (f"E {name} rerank R10", b + (RERANK, "R@10"), v[3]), (f"E {name} rerank MRR", b + (RERANK, "MRR@10"), v[4]),
              (f"E {name} dense R10", b + (DENSE, "R@10"), v[5]), (f"E {name} dR10", st + ("R@10", "diff"), v[6]),
              (f"E {name} dR10 lo", st + ("R@10", "ci95", 0), v[7]), (f"E {name} dR10 hi", st + ("R@10", "ci95", 1), v[8]),
              (f"E {name} dMRR", st + ("MRR@10", "diff"), v[9]), (f"E {name} dMRR lo", st + ("MRR@10", "ci95", 0), v[10]),
              (f"E {name} dMRR hi", st + ("MRR@10", "ci95", 1), v[11]), (f"E {name} mcn a_only", st + ("mcnemar_hit10", "a_only"), v[12]),
              (f"E {name} mcn b_only", st + ("mcnemar_hit10", "b_only"), v[13])]
        if len(v) == 15:
            E.append((f"E {name} mcn p", st + ("mcnemar_hit10", "exact_p_two_sided"), v[14]))
    PW = ["0.20 68 90 0.79 0.60", "0.25 85 113 0.77 0.49", "0.28 96 127 0.76 0.45", "0.35 120 160 0.76 0.36", "0.45 155 206 0.78 0.29"]
    for i, spec in enumerate(PW):
        v = spec.split()
        b = ("power", "rows", i)
        E += [(f"power[{i}] psi", b + ("psi",), v[0]), (f"power[{i}] n80", b + ("n_80pct",), v[1]), (f"power[{i}] n90", b + ("n_90pct",), v[2]),
              (f"power[{i}] sim@n", b + ("sim_exact_power_at_n_80pct",), v[3]), (f"power[{i}] sim@50", b + ("sim_exact_power_at_n50",), v[4])]
    for qs, spec in (("original", "4.96 48 4.0 2"), ("reworded", "1.66 29 0.62 21")):
        v = spec.split()
        b = ("lexical_overlap_summary", qs)
        E += [(f"overlap {qs} hit mean", b + ("bm25_hit_mean_overlap",), v[0]), (f"overlap {qs} n_hit", b + ("n_hit",), v[1]),
              (f"overlap {qs} miss mean", b + ("bm25_miss_mean_overlap",), v[2]), (f"overlap {qs} n_miss", b + ("n_miss",), v[3])]
    W = {"dense_raw": "0.20 0.30 0.138", "dense_clean": "0.52 0.54 0.377", "dense_clean_dates": "0.54 0.62 0.439", "bm25_clean": "0.90 0.96 0.732",
         "hybrid_clean": "0.64 0.84 0.553", "hybrid_raw": "0.36 0.46 0.293", "rerank_hybrid_clean": "0.88 0.88 0.755",
         "rerank_dense_clean": "0.80 0.80 0.693", "dense_clean_alt_instruction": "0.52 0.58 0.420"}
    for v_, spec in W.items():
        v = spec.split()
        b = ("supplementary_5_1w", "ablation_original_wording_v2_labels", v_)
        E += [(f"5.1w {v_} R5", b + ("R@5",), v[0]), (f"5.1w {v_} R10", b + ("R@10",), v[1]), (f"5.1w {v_} MRR", b + ("MRR@10",), v[2])]
    PP = {"bm25_clean": "0.35 0.50 0.161", "dense_clean": "0.40 0.60 0.372", "dense_raw": "0.15 0.35 0.113", "hybrid_clean": "0.40 0.45 0.296",
          "rerank_dense_clean": "0.50 0.65 0.364", "rerank_hybrid_clean": "0.50 0.65 0.372"}
    for v_, spec in PP.items():
        v = spec.split()
        b = ("supplementary_5_1w", "paraphrase_probe_metrics", v_)
        E += [(f"probe {v_} R5", b + ("R@5",), v[0]), (f"probe {v_} R10", b + ("R@10",), v[1]), (f"probe {v_} MRR10", b + ("MRR@10",), v[2])]
    E += [("first-rank mismatches", ("first_rank_mismatches_vs_stored", "__len__"), "0"),
          ("reworded probe-derived rows", ("exposure", "reworded", "probe_derived_rows"), "20")]
    return E


def _get(obj, path):
    for k in path:
        obj = len(obj) if k == "__len__" else obj[k]
    return obj


def _matches(got, expected: str) -> bool:
    if got is None:
        return False
    if expected.startswith("<"):
        return got < float(expected[1:])
    if "." not in expected:
        return abs(float(got) - int(expected)) < 1e-12
    decimals = len(expected.split(".")[1])
    return abs(float(got) - float(expected)) <= 0.5 * 10 ** -decimals + 1e-9


def cross_check(out: dict) -> dict:
    fails, n = [], 0
    for label, path, exp in _expected():
        n += 1
        try:
            got = _get(out, path)
        except (KeyError, IndexError, TypeError) as exc:
            fails.append({"check": label, "expected": exp, "got": f"missing ({exc!r})"})
            continue
        if not _matches(got, exp):
            fails.append({"check": label, "expected": exp, "got": got})
    return {"source": "5.1y investigation tables (retrieval.md: Tables A-E, conditional CIs, pooled, power, overlap, 5.1w supplementary), "
                      "compared at their printed precision", "n_checks": n, "n_failed": len(fails), "failures": fails}


# ================================================================ markdown rendering
def _f(x, d=3, sign=False):
    return "—" if x is None else (f"{x:+.{d}f}" if sign else f"{x:.{d}f}")


def _ci(c, d=3):
    return "—" if not c else f"[{c[0]:+.{d}f}, {c[1]:+.{d}f}]"


def _p(p):
    return f"{p:.2g}" if p < 1e-3 else f"{p:.4f}"


def render_md(o: dict) -> str:
    L = ["# Task 5.1y - retrieval assessment from stored DEV per-case results", "",
         f"> {o['honesty']}", "",
         f"Run `{o['integrity']['run_id']}` (`{o['integrity']['authorization_id']}`). Inputs hash-verified; first-rank mismatches vs stored: "
         f"{len(o['first_rank_mismatches_vs_stored'])}. Cross-check vs the investigation tables: {o['cross_check_vs_investigation']['n_checks'] - o['cross_check_vs_investigation']['n_failed']}"
         f"/{o['cross_check_vs_investigation']['n_checks']} match. Bootstrap {BOOT_REPS} resamples, seed {SEED}. Generated by `scripts/assess_5_1y_retrieval.py`.", "",
         "## A. Per arm (v3 labels, v2 rules, n=50 per set)", "",
         "| Set | Arm | R@5 | R@10 | MRR@10 | MRR@5 | hits@10 | errors | p50 s | p95 s | max s | = stored |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for qs in SETS:
        for s in SYSTEMS:
            m, lat = o["per_arm"][qs][s], o["latency"]["aggregates"][f"{qs}:{s}"]
            L.append(f"| {qs} | {s} | {_f(m['R@5'])} | {_f(m['R@10'])} | {_f(m['MRR@10'])} | {_f(m['MRR@5'])} | {m['hits@10']} | {m['errors']} | "
                     f"{_f(lat['p50_s'])} | {_f(lat['p95_s'])} | {_f(lat['max_s'])} | {'yes' if m['matches_stored'] else 'NO'} |")
    L += ["", "Latency: stored aggregates only; **per-case latency was not persisted**, so p50/p95 cannot be recomputed.", "",
          "## B. Per template (R@5 / R@10 / MRR@10)", "", "| Set | Arm | EMP (n=38) | VAR (n=12) |", "|---|---|---|---|"]
    for qs in SETS:
        for s in SYSTEMS:
            t = o["per_template"][qs][s]
            L.append(f"| {qs} | {s} | " + " | ".join(f"{_f(t[p]['R@5'])} / {_f(t[p]['R@10'])} / {_f(t[p]['MRR@10'])}" for p in PATTERNS) + " |")
    L += ["", "## C. Paired A - B, all 50 per set", "",
          "| Set | A - B | dR@10 [95% CI] | dMRR@10 [95% CI] | dR@5 [95% CI] | McNemar@10 A/B, p | McNemar@5 A/B, p | sign RR W/L/T, p | strat. CI dR@10 / dMRR | exact cond. CI dR@10 |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for qs in SETS:
        for a, b in COMPARE:
            st = o["paired"][qs]["all"][f"{a}-{b}"]
            m10, m5, sg = st["mcnemar_hit10"], st["mcnemar_hit5"], st["sign_rr"]
            L.append(f"| {qs} | {a} - {b} | {_f(st['R@10']['diff'], sign=True)} {_ci(st['R@10']['ci95'])} | {_f(st['MRR@10']['diff'], sign=True)} {_ci(st['MRR@10']['ci95'])} | "
                     f"{_f(st['R@5']['diff'], sign=True)} {_ci(st['R@5']['ci95'])} | {m10['a_only']}/{m10['b_only']}, {_p(m10['exact_p_two_sided'])} | "
                     f"{m5['a_only']}/{m5['b_only']}, {_p(m5['exact_p_two_sided'])} | {sg['wins']}/{sg['losses']}/{sg['ties']}, {_p(sg['sign_p_two_sided'])} | "
                     f"{_ci(st['R@10_stratified']['ci95'])} / {_ci(st['MRR@10_stratified']['ci95'])} | {_ci(st['R@10_conditional_exact_ci95'])} |")
    L += ["", "Pooled original + reworded (cluster bootstrap over the 50 filings):", "", "| A - B | dR@10 [CI] | dMRR@10 [CI] |", "|---|---|---|"]
    for k, v in o["pooled_cluster_bootstrap"].items():
        L.append(f"| {k} | {_f(v['R@10']['diff'], sign=True)} {_ci(v['R@10']['ci95'])} | {_f(v['MRR@10']['diff'], sign=True)} {_ci(v['MRR@10']['ci95'])} |")
    L += ["", "Holm (reworded family of 8, alpha 0.05):", ""]
    for k, v in o["holm_reworded_family"]["tests"].items():
        L.append(f"- {k}: p={_p(v['p'])}, Holm p={_p(v['p_holm'])}, {'survives' if v['reject'] else 'does not survive'}")
    L += ["", "## D. Per template, rerank - bm25 and dense_clean - bm25", "", "| Set / subset | n | rerank - bm25 dR@10; dMRR; McNemar@10 | dense_clean - bm25 dR@10; dMRR; McNemar@10 |", "|---|---|---|---|"]
    for qs in SETS:
        for sub in ("employee_template", "varied"):
            cells = []
            for a in (RERANK, DENSE):
                st = o["paired"][qs][sub][f"{a}-{BM25}"]
                m = st["mcnemar_hit10"]
                cells.append(f"{_f(st['R@10']['diff'], sign=True)} {_ci(st['R@10']['ci95'])}; {_f(st['MRR@10']['diff'], sign=True)} {_ci(st['MRR@10']['ci95'])}; "
                             f"{m['a_only']}/{m['b_only']}, p={_p(m['exact_p_two_sided'])}")
            L.append(f"| {qs} {sub} | {o['paired'][qs][sub][f'{RERANK}-{BM25}']['n']} | " + " | ".join(cells) + " |")
    L += ["", "## E. Reworded subsets", "", f"Probe-derived rule: {o['probe_identification']['rule']}", "",
          f"Near-copy: {o['probe_identification']['near_copy_rule']} ({o['probe_identification']['similarity_metric']}). "
          f"Probe-derived rows with same-source similarity < 0.5 (second exposure of the source item, not a text copy): "
          f"{', '.join(o['probe_identification']['probe_derived_rows_with_low_text_similarity_lt_0_5']) or 'none'}. "
          f"Similarity alone separates membership: {o['probe_identification']['similarity_alone_separates_membership']}.", "",
          "| Subset | n | bm25 R@10 / MRR | rerank R@10 / MRR | dense_clean R@10 | rerank - bm25 dR@10 [CI]; dMRR [CI]; McNemar |", "|---|---|---|---|---|---|"]
    for name, r in o["reworded_subsets"].items():
        if not r["n"]:
            L.append(f"| {name} | 0 | — | — | — | — |")
            continue
        st = r[f"{RERANK}-{BM25}"]
        m = st["mcnemar_hit10"]
        L.append(f"| {name} | {r['n']} | {_f(r[BM25]['R@10'])} / {_f(r[BM25]['MRR@10'])} | {_f(r[RERANK]['R@10'])} / {_f(r[RERANK]['MRR@10'])} | {_f(r[DENSE]['R@10'])} | "
                 f"{_f(st['R@10']['diff'], sign=True)} {_ci(st['R@10']['ci95'])}; {_f(st['MRR@10']['diff'], sign=True)} {_ci(st['MRR@10']['ci95'])}; "
                 f"{m['a_only']}/{m['b_only']}, p={_p(m['exact_p_two_sided'])} |")
    L += ["", "## Discordance, rerank_hybrid_clean vs adopted_bm25_clean (hit@10)", "", "| Set | qid | pattern | winner | top-10 ranks (base/bm25/dense/hybrid/rerank) | 5.1w full-slice rank, ORIGINAL wording, v2 labels: bm25 / hybrid / rerank_hyb / rerank_dense |", "|---|---|---|---|---|---|"]
    for qs in SETS:
        for r in o["discordance"]["rerank_vs_bm25_detail"][qs]:
            rk = "/".join("—" if r["ranks_top10"][s] is None else str(r["ranks_top10"][s]) for s in SYSTEMS)
            d = r["deep_ranks_5_1w_original_wording_v2_labels"] or {}
            dp = " / ".join(str(d.get(k, "—")) for k in ("bm25_clean", "hybrid_clean", "rerank_hybrid_clean", "rerank_dense_clean"))
            L.append(f"| {qs} | {r['qid']} | {r['pattern'][2:]} | {r['winner']} | {rk} | {dp} |")
    L += ["", f"## Power for +{POWER_DELTA} paired dR@10 (exact McNemar, two-sided 0.05)", "", "| psi | p10 / p01 | n 80% | n 90% | sim. exact power at n80 | power at n=50 |", "|---|---|---|---|---|---|"]
    for r in o["power"]["rows"]:
        L.append(f"| {r['psi']:.2f}{' (observed)' if r['observed'] else ''} | {r['p10']:.3f} / {r['p01']:.3f} | {r['n_80pct']} | {r['n_90pct']} | "
                 f"{r['sim_exact_power_at_n_80pct']:.2f} | {r['sim_exact_power_at_n50']:.2f} |")
    ex = o["exposure"]
    L += ["", "## Exposure", "", f"- **original** (n={ex['original']['n']}): {ex['original']['status']}.",
          f"- **reworded** (n={ex['reworded']['n']}): {ex['reworded']['status']}; {ex['reworded']['design_bias']}.",
          f"- **5.1w paraphrase probe** (n={ex['paraphrase_probe_5_1w']['n']}): {ex['paraphrase_probe_5_1w']['status']}.",
          f"- Human-written held-out narrative questions: {ex['human_written_held_out_narrative_questions']}. {ex['conclusion']}", ""]
    cc = o["cross_check_vs_investigation"]
    if cc["n_failed"]:
        L += ["## Cross-check failures", ""] + [f"- {f['check']}: expected {f['expected']}, got {f['got']}" for f in cc["failures"]] + [""]
    return "\n".join(L)


# ================================================================ CLI
def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--force", action="store_true", help="overwrite existing assessment outputs")
    args = ap.parse_args(argv)
    out_dir = args.out_dir if args.out_dir.is_absolute() else (Path.cwd() / args.out_dir)
    targets = (out_dir / "assessment.json", out_dir / "assessment.md")
    existing = [str(t) for t in targets if t.exists()]
    if existing and not args.force:
        print(f"5.1y: refusing to overwrite existing outputs (pass --force): {existing}", file=sys.stderr)
        return 2
    try:
        out = analyse()
    except IntegrityError as exc:
        print(f"5.1y: input integrity check failed - nothing written: {exc}", file=sys.stderr)
        return 2
    out["cross_check_vs_investigation"] = cross_check(out)
    out_dir.mkdir(parents=True, exist_ok=True)
    targets[0].write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    targets[1].write_text(render_md(out), encoding="utf-8")
    cc = out["cross_check_vs_investigation"]
    print(f"5.1y: wrote {targets[0]} and {targets[1]}; cross-check {cc['n_checks'] - cc['n_failed']}/{cc['n_checks']} match; "
          f"first-rank mismatches {len(out['first_rank_mismatches_vs_stored'])}")
    for f in cc["failures"]:
        print(f"  MISMATCH {f['check']}: expected {f['expected']} got {f['got']}")
    return 0 if cc["n_failed"] == 0 and not out["first_rank_mismatches_vs_stored"] else 1


if __name__ == "__main__":
    sys.exit(main())
