"""One explicitly invoked local silver/contract run; never formal authorization."""
from __future__ import annotations

import argparse
import json
import os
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

from src.eval import bounded_benchmark as bounded
from src.eval import heldout_registry as reg
from src.eval import retrieval_runner as scoring
from src.eval.benchmark_authorization import build_static_claims, canonical_digest, file_sha256

OUTPUT = ROOT / "reports/rag_quality_local_dev_5_1s"
FREEZE = ROOT / "reports/rag_quality_freeze_5_1q_final"
LABEL = "LOCAL DEV — AUTOMATED SILVER / CONTRACT EVALUATION"
# Pins transcribed from the separately identified 5.1q final summary and 5.1r preflight/payload.
# These are local integrity baselines, not signatures or independently authenticated authority.
PINS = {
    "parent_dataset_digest_sha256": "e5d83991d48abbb7a3d2f7e02c20bddb49f0a6382f4773ce39a9dd2d0503c376",
    "parent_registry_digest_sha256": "791bcead4bd2d4c5dd2ee7b8b17e38da87a243e5dca2379a79d0f74020911efe",
    "freeze_subset_digest_sha256": "e75521abeca41249fed99da9e17cb1e1290a20679e22b2edb29006af85fcfe6f",
    "scoring_specification_sha256": "c48cc6b7902e79dcf5049a4b83e8ecc061249440bc360980751b9331ea25dcaf",
    "production_index_identity_sha256": "158e6b0605ad483e882bef8611e7c3a3ecafc65100f246ab99e91578048d5501",
    "eligible_question_ids_digest_sha256": "ac36d7e2034f4b5e790f7232519c1b06348db1b7a264d6c722ff4d8386766384",
}
FILE_PINS = {
    "freeze_candidate_manifest.json": "03ac8f519e4c5144b30142ce0c46ece8b89c011aa938ab33162c71db9c7633d3",
    "passage_matching_rules.md": "d6ba7962be7e37d3f9fcc6571120437a7ec26d1874070a3b59116ac9b4d12cb2",
    "contract_scoring_rules.md": "2456388435cc61de5d67ed9199a6b0bb2947b5352e268214a385748706bbc897",
}


def validate_inputs(dataset, claims, index_identity):
    if dataset.get("classification") != "CANDIDATE_HELDOUT":
        raise bounded.BenchmarkError("local mode only accepts the frozen DEV candidate pool")
    for key, expected in PINS.items():
        if claims.get(key) != expected:
            raise bounded.BenchmarkError(f"pinned {key} mismatch")
    if scoring.SCORING_SPEC_SHA256 != PINS["scoring_specification_sha256"]:
        raise bounded.BenchmarkError("scoring implementation mismatch")
    if index_identity != PINS["production_index_identity_sha256"]:
        raise bounded.BenchmarkError("production index identity mismatch")
    rows = dataset["rows"]
    if any(row.get("dataset_pool") != reg.POOL_CANDIDATE for row in rows):
        raise bounded.BenchmarkError("dataset pool substitution")
    if reg.registry_digest(rows) != PINS["parent_registry_digest_sha256"]:
        raise bounded.BenchmarkError("pinned registry digest mismatch")
    bounded._validate_scope(rows, SimpleNamespace(payload=claims))


def safe_output(path=OUTPUT):
    # Fixed task output only; inspect lexical ancestors before resolving links.
    if Path(path).absolute() != OUTPUT.absolute():
        raise bounded.BenchmarkError("local output must be the fixed Task 5.1s report directory")
    for parent in (Path(path), *Path(path).parents):
        if parent.is_symlink() or getattr(parent, "is_junction", lambda: False)():
            raise bounded.BenchmarkError("output symlink/junction forbidden")
    return bounded._output_dir(path, OUTPUT)


def consume_local(output, claims):
    receipt = output / "local_run_consumed.json"
    bounded._write_new(receipt, json.dumps({
        "mode": "local-dev-scored", "independent_authentication": False,
        "claims_sha256": canonical_digest(claims),
        "policy": "ONE_LOCAL_ATTEMPT_CONSUMED_BEFORE_MODEL_OR_BACKEND_OPEN_NO_RETRY",
    }, indent=2).encode() + b"\n")
    return receipt


def store_inventory():
    from src.storage import get_storage
    from src.retrieval.production import load_production_contract
    storage = get_storage()
    contract = load_production_contract(ROOT)
    index = storage.index_dir_full(contract.phase_4_1_config_hash, contract.chunk_config_hash,
                                   contract.embedding_model, contract.embedding_model_revision)
    paths = [storage.xbrl_db, *index.rglob("*")]
    return {str(p): [p.stat().st_size, p.stat().st_mtime_ns] for p in paths if p.is_file()}


def install_io_boundary():
    """Fail Python-level production writes and network access; native store calls stay read-only."""
    from src.storage import get_storage
    storage = get_storage()
    protected = [storage.artifacts_root.resolve(), storage.xbrl_db.resolve(),
                 (ROOT / "data").resolve(), (ROOT / "eval_datasets").resolve(), FREEZE.resolve()]

    def audit(event, args):
        if event in ("socket.connect", "socket.getaddrinfo"):
            raise bounded.BenchmarkError("network disabled for local benchmark")
        candidates = []
        if event == "open" and isinstance(args[0], (str, bytes, os.PathLike)):
            mode, flags = args[1], args[2]
            if (mode and any(c in mode for c in "wax+")) or flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC):
                candidates.append(args[0])
        elif event in ("os.remove", "os.rmdir", "os.mkdir", "os.rename"):
            candidates.extend(args[:2] if event == "os.rename" else args[:1])
        for value in candidates:
            if not isinstance(value, (str, bytes, os.PathLike)):
                continue
            target = Path(os.fsdecode(value)).resolve()
            if any(target == root or root in target.parents for root in protected):
                raise bounded.BenchmarkError("production-data write forbidden")
    sys.addaudithook(audit)


def main(argv=None):
    parser = argparse.ArgumentParser(description=LABEL)
    parser.add_argument("--mode", required=True, choices=["local-dev-scored"])
    parser.add_argument("--acknowledge-local-dev-silver-evaluation", action="store_true")
    args = parser.parse_args(argv)
    if not args.acknowledge_local_dev_silver_evaluation:
        parser.error("explicit --acknowledge-local-dev-silver-evaluation is required")
    # Offline flags prohibit embedding downloads; they cannot enable execution.
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    os.environ["DO_NOT_TRACK"] = "1"
    try:
        output = safe_output()
        if (output / "local_run_consumed.json").exists():
            raise bounded.BenchmarkError("local attempt already consumed; no automatic rerun")
        for name, expected in FILE_PINS.items():
            if file_sha256(FREEZE / name) != expected:
                raise bounded.BenchmarkError(f"baseline file mismatch: {name}")
        from scripts import run_5_1r_benchmark as formal
        manifest, dataset = formal._validated_inputs()
        claims = build_static_claims(
            manifest, git_commit=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
            passage_rules_sha256=FILE_PINS["passage_matching_rules.md"],
            contract_rules_sha256=FILE_PINS["contract_scoring_rules.md"], implementation_identities={},
        )
        validate_inputs(dataset, claims, scoring.retrieval_identity(ROOT)["index_identity_hash"])
        before = store_inventory()
        install_io_boundary()
        cancel = threading.Event()
        signal.signal(signal.SIGINT, lambda *_: cancel.set())
        receipt = consume_local(output, claims)
        setup_start = time.monotonic()
        retriever = scoring.open_live_production_retriever(ROOT)
        contract_fn = formal._contract_evaluator()
        setup_seconds = time.monotonic() - setup_start
        result = bounded._run_bounded(
            rows=dataset["rows"], approval=SimpleNamespace(payload=claims), retriever=retriever,
            contract_fn=contract_fn, output_dir=output, allowed_output_root=OUTPUT,
            resource_probe=formal._resource_usage, cancel_event=cancel, consume=lambda: receipt,
            provenance={"execution_mode": "local-dev-scored", "evaluation_label": LABEL,
                        "independent_authentication": False, "operator_acknowledgment": True,
                        "local_claims_sha256": canonical_digest(claims),
                        "setup_seconds": setup_seconds,
                        "quarantined_count": 80, "threshold_policy": "DESCRIPTIVE_ONLY_NO_QUALITY_GATE",
                        "runtime_metadata": json.loads((output / "preflight_state.json").read_text())["runtime"],
                        "implementation_sha256": {str(p.relative_to(ROOT)): file_sha256(p) for p in
                            (Path(__file__), ROOT / "src/eval/bounded_benchmark.py",
                             ROOT / "src/eval/retrieval_runner.py", ROOT / "scripts/run_5_1r_benchmark.py")}},
        )
        unchanged = before == store_inventory()
        bounded._write_new(output / "postrun_integrity.json", json.dumps({
            "production_store_inventory_unchanged": unchanged,
            "inventory_sha256_before": canonical_digest(before),
            "output_sha256": {name: file_sha256(output / name) for name in
                              ("retrieval_results.jsonl", "contract_results.jsonl", "run_manifest.json")},
        }, indent=2).encode() + b"\n")
        if not unchanged:
            raise bounded.BenchmarkError("production store inventory changed")
        print(json.dumps(result, indent=2))
        return 0 if result["status"] == "COMPLETE" else 2
    except Exception as exc:
        # Exception type only: query text must never leak through backend errors.
        print(f"REFUSED: {type(exc).__name__}; stop, no retry", file=sys.stderr)
        for frame in traceback.extract_tb(exc.__traceback__):
            print(f"  {Path(frame.filename).name}:{frame.lineno} in {frame.name}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
