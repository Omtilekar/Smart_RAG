"""Bounded local DEV benchmark with complete startup before receipt creation."""
from __future__ import annotations

import argparse
import json
import os
import platform
import signal
import subprocess
import sys
import threading
import time
import traceback
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import run_5_1s_local_dev as local
from src.eval import bounded_benchmark as bounded
from src.eval.benchmark_authorization import build_static_claims, canonical_digest, file_sha256
from src.eval.local_run_receipts import Ledger, publish
from src.eval.local_runtime_boundary import allow_existing_lancedb_noop, install_boundary

OUTPUT = ROOT / "reports/rag_quality_baseline_5_1v"
LEDGER = ROOT / "reports/rag_quality_local_dev_receipts"
AUTHORIZATION = "task-5.1v-model-startup-baseline-one-attempt"
HEAD = "11513fea1576cf7111321e7fb712776f67d2bdcd"
HISTORICAL_PINS = {
    "reports/rag_quality_local_dev_5_1s/local_run_consumed.json": "032b16e91a53a66b7fa962987a4ca5acd4be08bd4940457404b10c3f82662f00",
    "src/eval/benchmark_authorization.py": "a51a07ada319f5c485cc4a862b50d50a673dd27c9d2e14e2c92bbc52ea44ee9e",
    "scripts/run_5_1r_benchmark.py": "e841b198765b7abc9ba9e81b794b6278de4e8b5261aa532473571ef26a61a6c8",
}


def output_directory():
    for path in (OUTPUT, *OUTPUT.parents, LEDGER):
        if path.is_symlink() or getattr(path, "is_junction", lambda: False)():
            raise bounded.BenchmarkError("output/ledger links forbidden")
    OUTPUT.mkdir(exist_ok=True)
    return OUTPUT


def preflight():
    if subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip() != HEAD:
        raise bounded.BenchmarkError("Git checkpoint mismatch")
    for path, expected in HISTORICAL_PINS.items():
        if file_sha256(ROOT / path) != expected:
            raise bounded.BenchmarkError("historical receipt or signed implementation mismatch")
    for name, expected in local.FILE_PINS.items():
        if file_sha256(local.FREEZE / name) != expected:
            raise bounded.BenchmarkError("freeze baseline mismatch")
    from scripts import run_5_1r_benchmark as formal
    from src.storage import get_storage
    from src.retrieval.production import load_production_contract, validate_production_table
    manifest, dataset = formal._validated_inputs()
    claims = build_static_claims(manifest, git_commit=HEAD,
        passage_rules_sha256=local.FILE_PINS["passage_matching_rules.md"],
        contract_rules_sha256=local.FILE_PINS["contract_scoring_rules.md"], implementation_identities={})
    local.validate_inputs(dataset, claims, local.scoring.retrieval_identity(ROOT)["index_identity_hash"])
    storage = get_storage()
    before = local.store_inventory()
    install_boundary(protected_roots=[storage.data_root, storage.artifacts_root,
        ROOT / "eval_datasets", ROOT / "configs", local.FREEZE,
        ROOT / "reports/rag_quality_local_dev_5_1s", ROOT / "reports/rag_quality_windows_5_1t"],
        protected_test=storage.artifacts_root / "eval/phase_2_4_test.json")
    from src.index.lancedb_index_full import open_database, open_chunk_table_read_only
    contract = load_production_contract(ROOT)
    path = storage.index_dir_full(contract.phase_4_1_config_hash, contract.chunk_config_hash,
                                 contract.embedding_model, contract.embedding_model_revision)
    with allow_existing_lancedb_noop(path, approved_root=path, approved_callers=(preflight.__code__,)):
        table = open_chunk_table_read_only(open_database(path))
    validate_production_table(table, contract)
    row_count = table.count_rows()
    with allow_existing_lancedb_noop(path, approved_root=path, approved_callers=(preflight.__code__,)):
        retriever = local.scoring.open_live_production_retriever(ROOT, read_only=True)
    from src.embeddings.model_registry import encode_queries, validate_vectors
    vectors = encode_queries(retriever._spec, retriever._model, ["Synthetic startup check"], batch_size=1)
    validate_vectors(vectors, expected_dimension=retriever._spec.dimension)
    if local.store_inventory() != before:
        raise bounded.BenchmarkError("store changed during read-only startup")
    usage = formal._resource_usage()
    bounds = claims["runtime_bounds"]
    if usage["process_rss_bytes"] > bounds["max_process_rss_bytes"] or usage["gpu_allocated_bytes"] > bounds["max_gpu_allocated_bytes"]:
        raise bounded.BenchmarkError("resource bound exceeded")
    metadata = {"python": platform.python_version(), "platform": platform.platform(),
                "row_count": row_count, "index_path": str(path), "duckdb_path": str(storage.xbrl_db),
                "packages": local.scoring._dep_versions(["torch", "lancedb", "duckdb", "sentence-transformers"]),
                "runtime_bounds": bounds, "initial_usage": usage,
                "index_identity": contract.index_identity_hash,
                "historical_pins": HISTORICAL_PINS, "frozen_pins": local.PINS,
                "store_inventory_sha256": canonical_digest(before)}
    return dataset, claims, before, metadata, formal, retriever


def main(argv=None):
    parser = argparse.ArgumentParser(description=local.LABEL)
    parser.add_argument("--mode", required=True, choices=["local-dev-scored"])
    parser.add_argument("--acknowledge-local-dev-silver-evaluation", action="store_true")
    parser.add_argument("--new-run", action="store_true", help="consume this task's one authorization")
    parser.add_argument("--preflight-only", action="store_true")
    args = parser.parse_args(argv)
    if not args.acknowledge_local_dev_silver_evaluation or args.new_run == args.preflight_only:
        parser.error("acknowledgment and exactly one of --new-run/--preflight-only required")
    for name in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_HUB_DISABLE_TELEMETRY", "DO_NOT_TRACK"):
        os.environ[name] = "1"
    output_directory()
    try:
        dataset, claims, before, metadata, formal, retriever = preflight()
        if args.preflight_only:
            publish(OUTPUT / "verified_preflight.json", metadata)
            publish(OUTPUT / "preflight_store_inventory.json", before)
            print("PREFLIGHT_PASSED; no receipt consumed; no question executed")
            return 0
        for name in ("retrieval_results.jsonl", "contract_results.jsonl", "run_manifest.json", "execution_outcome.json"):
            if (OUTPUT / name).exists():
                raise bounded.BenchmarkError("existing run output; no retry")
        with Ledger(LEDGER) as ledger:
            run_id = ledger.create(authorization_id=AUTHORIZATION, claims=claims,
                                   expected_claims=claims, acknowledgment=True)
            ledger.transition(run_id, "RUNNING")
            publish(OUTPUT / "run_start.json", {"run_id": run_id, "authorization_id": AUTHORIZATION,
                    "receipt_store": str(LEDGER), "metadata": metadata})
            publish(OUTPUT / "run_store_inventory_before.json", before)
            state, result, error = "FAILED", None, None
            cancel = threading.Event()
            signal.signal(signal.SIGINT, lambda *_: cancel.set())
            try:
                start = time.monotonic()
                evaluator = formal._contract_evaluator()
                setup_seconds = time.monotonic() - start
                result = bounded._run_bounded(rows=dataset["rows"], approval=SimpleNamespace(payload=claims),
                    retriever=retriever, contract_fn=evaluator, output_dir=OUTPUT, allowed_output_root=OUTPUT,
                    resource_probe=formal._resource_usage, cancel_event=cancel,
                    consume=lambda: LEDGER / run_id / "001.json",
                    provenance={"execution_mode": "local-dev-scored", "evaluation_label": local.LABEL,
                        "run_id": run_id, "authorization_id": AUTHORIZATION,
                        "operator_acknowledgment": True, "independent_authentication": False,
                        "runtime_metadata": metadata, "setup_seconds": setup_seconds,
                        "implementation_sha256": {p: file_sha256(ROOT / p) for p in (
                            "scripts/run_5_1v_local_dev.py", "src/eval/local_run_receipts.py",
                            "src/eval/local_runtime_boundary.py", "src/eval/bounded_benchmark.py",
                            "src/eval/retrieval_runner.py")}})
                state = "COMPLETED" if result["status"] == "COMPLETE" else "INTERRUPTED" if cancel.is_set() else "FAILED"
            except BaseException as exc:
                state = "INTERRUPTED" if isinstance(exc, KeyboardInterrupt) else "FAILED"
                error = {"type": type(exc).__name__, "frames": [
                    {"file": Path(f.filename).name, "line": f.lineno, "function": f.name}
                    for f in traceback.extract_tb(exc.__traceback__)]}
            finally:
                after = local.store_inventory()
                unchanged = before == after
                if not unchanged:
                    state = "FAILED"
                publish(OUTPUT / "run_store_inventory_after.json", after)
                ledger.transition(run_id, state)
                publish(OUTPUT / "execution_outcome.json", {"run_id": run_id, "receipt_state": state,
                    "production_store_unchanged": unchanged, "error": error,
                    "historical_receipt_unchanged": all(file_sha256(ROOT / p) == h for p,h in HISTORICAL_PINS.items()),
                    "question_counts": result["question_counts"] if result else None,
                    "outputs_sha256": {p.name: file_sha256(p) for p in OUTPUT.glob("*results.jsonl")}})
            print(json.dumps({"run_id": run_id, "receipt_state": state, "error": error,
                              "question_counts": result["question_counts"] if result else None}))
            return 0 if state == "COMPLETED" else 2
    except Exception as exc:
        print("PREFLIGHT_REFUSED: " + type(exc).__name__, file=sys.stderr)
        for f in traceback.extract_tb(exc.__traceback__):
            print(f"{Path(f.filename).name}:{f.lineno} {f.name}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
