"""Authenticate and execute exactly one bounded Task 5.1r DEV benchmark."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import duckdb  # noqa: E402
import psutil  # noqa: E402
import torch  # noqa: E402

from scripts import finalize_5_1q_freeze as finalizer  # noqa: E402
from src.api.dependencies import build_production_gazetteer  # noqa: E402
from src.api.scope import (  # noqa: E402
    ACTION_REFUSE, DENSE_CORPUS_FISCAL_YEAR_WINDOW, REASON_COMPANY_AMBIGUOUS,
    REASON_COMPANY_REQUIRED, REASON_YEAR_UNSUPPORTED, ScopePolicy,
)
from src.config import get_settings  # noqa: E402
from src.eval import retrieval_runner as runner  # noqa: E402
from src.eval.benchmark_authorization import (  # noqa: E402
    AuthorizationError, build_static_claims, file_sha256, load_trusted_signer,
    loads_strict, verify_signed_approval,
)
from src.eval.bounded_benchmark import BenchmarkError, run_bounded_benchmark  # noqa: E402
from src.eval.tag_registry import get_registry  # noqa: E402
from src.guards.input import check_input  # noqa: E402
from src.router.understanding import QueryUnderstandingExtractor  # noqa: E402
from src.storage import get_storage  # noqa: E402

FREEZE_DIR = ROOT / "reports/rag_quality_freeze_5_1q_final"
OUTPUT_ROOT = ROOT / "reports/rag_quality_authorization_5_1r"


def _external_json(path: Path) -> dict:
    resolved, root = Path(path).resolve(strict=True), ROOT.resolve()
    if resolved == root or root in resolved.parents:
        raise AuthorizationError("approval envelope must be supplied from outside the repository")
    value = loads_strict(resolved.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise AuthorizationError("approval envelope must be a JSON object")
    return value


def _contract_evaluator():
    """Build the current deterministic input/scope policy with production identities."""
    settings = get_settings()
    con = duckdb.connect(str(get_storage().xbrl_db), read_only=True)
    try:
        gazetteer = build_production_gazetteer(con)
    finally:
        con.close()
    registry = get_registry()
    policy = ScopePolicy(QueryUnderstandingExtractor(
        gazetteer, registry, fiscal_year_window=DENSE_CORPUS_FISCAL_YEAR_WINDOW,
    ), filtering_supported=True, allow_unscoped=False)

    def evaluate(question: str) -> dict:
        guard = check_input(question, max_length=settings.input_guard_max_length)
        if not guard.allowed and guard.reason_code != "out_of_scope":
            return {"behavior": "GUARD_REJECTION", "reason_code": guard.reason_code}
        understanding = policy.understanding(question)
        decision = policy.decide(question)
        if decision.action == ACTION_REFUSE:
            if decision.reason_code in (REASON_COMPANY_AMBIGUOUS, REASON_COMPANY_REQUIRED):
                behavior = "CLARIFICATION_REQUIRED"
            elif decision.reason_code == REASON_YEAR_UNSUPPORTED and understanding.fiscal_years \
                    and max(understanding.fiscal_years) < DENSE_CORPUS_FISCAL_YEAR_WINDOW[0]:
                behavior = "OUT_OF_CORPUS"
            elif decision.reason_code == REASON_YEAR_UNSUPPORTED and not understanding.fiscal_years:
                behavior = "CLARIFICATION_REQUIRED"
            else:
                behavior = "GUARD_REJECTION"
            return {"behavior": behavior, "reason_code": decision.reason_code}
        if understanding.xbrl_concepts and not understanding.fiscal_years:
            return {"behavior": "CLARIFICATION_REQUIRED", "reason_code": "scope_period_required"}
        return {"behavior": "RETRIEVAL_PERMITTED", "reason_code": decision.label}

    return evaluate


def _validated_inputs() -> tuple[dict, dict]:
    inputs, _, _ = finalizer.build_inputs()  # read-only source revalidation; TEST content and index remain closed
    manifest_path = FREEZE_DIR / "freeze_candidate_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if finalizer.freeze.verify_freeze_manifest(manifest, **inputs):
        raise AuthorizationError("freeze manifest failed deterministic recomputation")
    if runner.SCORING_SPEC_SHA256 != manifest["scoring_specification"]["canonical_sha256"]:
        raise AuthorizationError("current scoring specification differs from freeze")
    if runner.retrieval_identity(ROOT)["index_identity_hash"] != manifest["retrieval_settings"]["index_identity_hash"]:
        raise AuthorizationError("current production index identity differs from freeze")
    dataset = runner.load_dataset(finalizer.PARENT / "candidate_registry.json")
    return manifest, dataset


def _resource_usage() -> dict[str, int]:
    gpu = int(torch.cuda.memory_allocated()) if torch.cuda.is_available() else 0
    return {"process_rss_bytes": int(psutil.Process().memory_info().rss), "gpu_allocated_bytes": gpu}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="One externally authorized retrieval-only DEV benchmark.")
    parser.add_argument("--approval-envelope", required=True, type=Path)
    parser.add_argument("--trusted-signer-registry", required=True, type=Path)
    parser.add_argument("--trusted-registry-sha256", required=True)
    parser.add_argument("--ledger-dir", required=True, type=Path)
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_ROOT)
    args = parser.parse_args(argv)
    try:
        manifest, dataset = _validated_inputs()
        git_commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        expected = build_static_claims(
            manifest, git_commit=git_commit,
            passage_rules_sha256=file_sha256(FREEZE_DIR / "passage_matching_rules.md"),
            contract_rules_sha256=file_sha256(FREEZE_DIR / "contract_scoring_rules.md"),
            implementation_identities={
                path: file_sha256(ROOT / path) for path in (
                    "requirements.txt", "src/eval/retrieval_runner.py",
                    "src/eval/benchmark_authorization.py", "src/eval/bounded_benchmark.py",
                    "scripts/run_5_1r_benchmark.py",
                )
            },
        )
        envelope = _external_json(args.approval_envelope)
        signer_id = envelope.get("signer_id")
        if not isinstance(signer_id, str):
            raise AuthorizationError("approval envelope signer_id is missing")
        signer = load_trusted_signer(
            args.trusted_signer_registry, expected_registry_sha256=args.trusted_registry_sha256,
            signer_id=signer_id, repo_root=ROOT,
        )
        approval = verify_signed_approval(envelope, signer=signer, expected_static_claims=expected)

        # No production index/model/contract data is opened until authenticity and every bound identity pass.
        retriever = runner.open_live_production_retriever(ROOT)
        contract_fn = _contract_evaluator()
        result = run_bounded_benchmark(
            rows=dataset["rows"], approval=approval, retriever=retriever, contract_fn=contract_fn,
            ledger_dir=args.ledger_dir, repo_root=ROOT, output_dir=args.output_dir,
            allowed_output_root=OUTPUT_ROOT, resource_probe=_resource_usage,
        )
    except (AuthorizationError, BenchmarkError, runner.RunnerError, OSError, ValueError) as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
