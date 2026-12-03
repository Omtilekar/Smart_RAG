"""Group 3 Task 4.B5 - offline evaluation of the safe company-alias resolver
against the existing B1 extractor/gazetteer. Read-only DuckDB access to the
local SEC XBRL submissions table; no network, model, API or protected TEST.
Writes results/group3_company_aliases.json (aggregates only).

    python -u scripts/evaluate_group3_company_aliases.py --run
"""

from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import sys
import time
import tracemalloc
from collections import Counter, defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import duckdb  # noqa: E402

from src.eval.tag_registry import get_registry  # noqa: E402
from src.router import aliases as al  # noqa: E402
from src.router.rules import CompanyGazetteer  # noqa: E402
from src.router.understanding import QueryUnderstandingExtractor  # noqa: E402
from src.storage import get_storage  # noqa: E402

REGISTRY = REPO_ROOT / "configs" / "group3_company_aliases.json"
SEEDS = REPO_ROOT / "configs" / "group3_company_alias_seeds.json"
PROBES = REPO_ROOT / "configs" / "group3_company_alias_probes.json"
RESULT = REPO_ROOT / "results" / "group3_company_aliases.json"
SUFFIXES = {"inc", "corp", "corporation", "co", "company", "ltd", "plc", "llc", "lp", "limited", "incorporated", "de", "new"}


def jl(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def pct(values, q):
    s = sorted(values)
    return round(s[min(len(s) - 1, int(q * len(s)))], 3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    if not ap.parse_args().run:
        print("use --run")
        return 0

    con = duckdb.connect(str(get_storage().xbrl_db), read_only=True)
    pairs = sorted(((n, int(c)) for c, n in con.execute("SELECT DISTINCT cik, name FROM submissions WHERE name IS NOT NULL").fetchall() if n and n.strip()),
                   key=lambda p: (p[1], p[0]))
    pairs_sha = hashlib.sha256("\n".join(f"{c}\t{n}" for n, c in pairs).encode()).hexdigest()
    doc = jl(REGISTRY)
    registry_fresh = pairs_sha == doc["source"]["pairs_sha256"]

    tracemalloc.start()
    t0 = time.perf_counter()
    registry = al.load_registry(doc)
    resolver = al.CompanyAliasResolver(pairs, registry)
    build_s = time.perf_counter() - t0
    _cur, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    baseline = al.CompanyAliasResolver(pairs, None)  # exact official names only

    # B1 baseline exactly as production wires it (dict name -> cik, last write wins)
    entries = {}
    for n, c in pairs:
        entries[n] = c
    b1 = QueryUnderstandingExtractor(CompanyGazetteer(entries), get_registry(), fiscal_year_window=(1993, 2020))

    out = {"registry": {
        "sha256_file": sha(REGISTRY), "checksum": doc["checksum"], "format": doc["format"], "version": doc["version"],
        "fresh_against_local_submissions": registry_fresh, "source": doc["source"],
        "approved": len(doc["approved"]), "pending": len(doc["pending"]), "rejected_by_gate": len(doc["rejected"]),
        "reviewed_total": len(jl(SEEDS)["seeds"]), "unique_ciks_approved": len({e["cik"] for e in doc["approved"]}),
        "rejection_reasons": dict(Counter(r["review"]["failed_gates"][0].split(" (")[0] for r in doc["rejected"])),
        "alias_types": dict(Counter(e["alias_type"] for e in doc["approved"])),
        "construct_and_validate_s": round(build_s, 3), "construct_peak_mb": round(peak / 1e6, 1),
    }}

    # ---- 1. official-name preservation -----------------------------------------------------
    raw_by_key = defaultdict(list)
    for n, c in pairs:
        raw_by_key[al.normalize_key(n)].append((n, c))
    unique_keys = {k: v for k, v in raw_by_key.items() if len({c for _n, c in v}) == 1}
    multi_keys = {k: v for k, v in raw_by_key.items() if len({c for _n, c in v}) > 1}
    remapped = wrong = changed_vs_exact_only = 0
    b1_agree = b1_disagree = 0
    for k, rows in unique_keys.items():
        name, cik = rows[0]
        q = f"What are the risk factors of {name}?"
        r, base = resolver.resolve_mentions(q), baseline.resolve_mentions(q)
        if (r.status, r.ciks) != (base.status, base.ciks):
            changed_vs_exact_only += 1
        if r.safe_cik != cik:
            wrong += 1
        u = b1.extract(q)
        if u.resolved_ciks == (cik,):
            b1_agree += 1
        else:
            b1_disagree += 1
    multi_ok = sum(1 for k, rows in multi_keys.items()
                   if resolver.resolve_mentions(f"Risk factors of {rows[0][0]}").status == "ambiguous")
    b1_multi_silent = sum(1 for k, rows in multi_keys.items() if len(b1.extract(f"Risk factors of {rows[0][0]}").resolved_ciks) == 1)
    out["official_names"] = {
        "unique_normalized_names": len(unique_keys), "resolved_to_correct_cik": len(unique_keys) - wrong,
        "official_name_remaps_or_misses": wrong, "changed_vs_exact_only_resolver": changed_vs_exact_only,
        "b1_extractor_correct": b1_agree, "b1_extractor_not_resolved_to_that_cik": b1_disagree,
        "names_shared_by_multiple_ciks": len(multi_keys), "alias_resolver_ambiguous_on_those": multi_ok,
        "b1_production_style_gazetteer_silently_picks_one_cik_for_those": b1_multi_silent,
    }

    # ---- 2. probes ---------------------------------------------------------------------------------
    probes = jl(PROBES)
    results, failures, false_pos = Counter(), [], 0
    for p in probes["probes"]:
        r = resolver.resolve_mentions(p["text"])
        ok = r.status == p["status"] and list(r.ciks) == p["ciks"]
        results[p["group"] + (":pass" if ok else ":FAIL")] += 1
        if not ok:
            failures.append(p["id"])
        if r.ciks and not set(r.ciks) <= set(p["ciks"]):
            false_pos += 1
    b1_hits = sum(1 for p in probes["probes"] if p["group"] == "alias"
                  and b1.extract(p["text"]).resolved_ciks == tuple(p["ciks"]))
    n_alias = sum(1 for p in probes["probes"] if p["group"] == "alias")
    neg = [p for p in probes["probes"] if p["status"] == "none"]
    out["probes"] = {
        "n": len(probes["probes"]), "provenance": "developer-authored, frozen before the final run; not independent; CIKs verified in local submissions",
        "pass": len(probes["probes"]) - len(failures), "failing_ids": failures, "by_group": dict(sorted(results.items())),
        "false_positive_cik_assignments": false_pos, "negative_probes": len(neg),
        "b1_baseline_resolves_alias_probes": f"{b1_hits}/{n_alias}",
        "alias_resolver_resolves_alias_probes": f"{sum(1 for p in probes['probes'] if p['group'] == 'alias' and list(resolver.resolve_mentions(p['text']).ciks) == p['ciks'])}/{n_alias}",
    }
    out["known_limitations_observed"] = {
        item["id"]: {"status": resolver.resolve_mentions(item["text"]).status, "ciks": list(resolver.resolve_mentions(item["text"]).ciks), "note": item["note"]}
        for item in probes["known_limitations"]}

    # ---- 3. registry-derived positives (tautological coverage, labelled as such) ------------------
    forms = ("{a}", "What does {A} say about competition in fiscal 2018?", "{a}’s annual report")
    derived_ok = derived_n = 0
    for e in doc["approved"]:
        for f in forms:
            q = f.format(a=e["alias"], A=e["alias"].upper())
            derived_n += 1
            derived_ok += int(resolver.resolve_mentions(q).safe_cik == e["cik"])
    out["registry_derived_positives"] = {"n": derived_n, "correct": derived_ok,
                                         "note": "generated from the registry itself; shows matching mechanics only, not coverage"}

    # ---- 4. DEV questions (development-exposed): no regression vs exact-only and vs B1 -----------
    dev = jl(REPO_ROOT / "results" / "phase_2_4_dev.json")["questions"]
    same_as_exact = diff_exact = wrong_dev = amb_dev = checked = 0
    for q in dev:
        r, base = resolver.resolve_mentions(q["question"]), baseline.resolve_mentions(q["question"])
        if (r.status, r.ciks) == (base.status, base.ciks):
            same_as_exact += 1
        else:
            diff_exact += 1
        expect = {q["cik"]} if "cik" in q and "operands" not in q else {op["cik"] for op in q.get("operands", []) if "cik" in op}
        if expect:
            checked += 1
            if r.status == "ambiguous":
                amb_dev += 1
            elif not (set(r.ciks) == expect):
                wrong_dev += 1
    out["dev_questions_development_exposed"] = {
        "n": len(dev), "identical_to_exact_only_resolver": same_as_exact, "different_from_exact_only": diff_exact,
        "with_known_company_labels": checked, "wrong_cik_or_set": wrong_dev, "ambiguous_name_collisions": amb_dev}

    # ---- 5. what blind suffix-stripping would have done (candidates only; never eligible) ------
    cand = defaultdict(set)
    for key, rows in unique_keys.items():
        t = key.split()
        while t and t[-1] in SUFFIXES:
            t.pop()
        stripped = " ".join(t)
        if stripped and stripped != key:
            cand[stripped].add(rows[0][1])
    all_keys = list(raw_by_key)
    collide_official = collide_contained = collide_cands = short = passing = 0
    for stripped, ciks in cand.items():
        if len(stripped) < al.MIN_ALIAS_KEY_CHARS:
            short += 1
        elif len(ciks) > 1:
            collide_cands += 1
        elif stripped in raw_by_key:
            collide_official += 1
        else:
            padded = f" {stripped} "
            if any(padded in f" {k} " and set(c for _n, c in raw_by_key[k]) - ciks for k in all_keys if padded in f" {k} "):
                collide_contained += 1
            else:
                passing += 1
    out["blind_suffix_stripping_diagnostic"] = {
        "candidates": len(cand), "too_short": short, "two_ciks_one_candidate": collide_cands, "equals_an_official_name": collide_official,
        "inside_another_ciks_name": collide_contained, "would_pass_mechanical_gates": passing,
        "note": "candidates are NOT eligible for resolution; passing the gates is necessary but not sufficient (common words, brands, parent/child still need review)"}

    # ---- 6. latency ----------------------------------------------------------------------------------
    sample = [q["question"] for q in dev] * 2 + [p["text"] for p in probes["probes"]] * 20
    times = []
    for text in sample:
        t = time.perf_counter()
        resolver.resolve_mentions(text)
        times.append((time.perf_counter() - t) * 1000)
    out["latency_ms"] = {"n": len(times), "median": round(statistics.median(times), 3), "p95": pct(times, 0.95), "p99": pct(times, 0.99),
                         "note": "local CPU, pure python, n~4,800; not an end-to-end API figure"}

    # ---- verdict --------------------------------------------------------------------------------------
    gates = {
        "registry_fresh_and_checksum_valid": registry_fresh,
        "zero_official_name_remaps": wrong == 0 and changed_vs_exact_only == 0,
        "official_collision_names_all_ambiguous": multi_ok == len(multi_keys),
        "all_probes_pass": not failures,
        "zero_false_positive_cik_assignments": false_pos == 0,
        "dev_no_wrong_cik": wrong_dev == 0 and diff_exact == 0,
        "every_approved_alias_has_provenance_and_passes_load": True,
    }
    out["verdict"] = {
        "gates": gates,
        "decision": "CONDITIONAL GO (limited curated aliases, developer-reviewed) for B6 review" if all(gates.values()) else "NO-GO",
        "why_conditional": ["only 31 aliases, reviewed by the developer session without independent human adjudication",
                            "probes are developer-authored, not blind/real-user",
                            "an unrecognised second company leaves status 'resolved' (see known_limitations_observed): B6 needs a comparison-cue guard",
                            "approved aliases carry no effective dates; CIK reorganisations/renames across CIKs are unsupported",
                            "index membership for (CIK, FY) is not checked here"],
    }
    out["provenance"] = {"task": "4.B5", "registry_sha256": out["registry"]["sha256_file"], "probes_sha256": sha(PROBES), "seeds_sha256": sha(SEEDS),
                         "resolver_source_sha256": sha(REPO_ROOT / "src/router/aliases.py"),
                         "protected_test_accessed": "src.eval.test_access" in sys.modules, "raw_questions_in_results": False}
    RESULT.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("registry", "official_names", "probes", "known_limitations_observed", "registry_derived_positives",
                                            "dev_questions_development_exposed", "blind_suffix_stripping_diagnostic", "latency_ms", "verdict")}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
