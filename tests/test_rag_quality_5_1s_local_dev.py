"""Synthetic-only local intent, tampering, isolation, replay and scoring checks."""
import copy
import json
import subprocess
import sys
import threading
from types import SimpleNamespace

import pytest

from scripts import run_5_1s_local_dev as local
from src.eval import bounded_benchmark as bounded
from src.eval import heldout_registry as reg
from test_rag_quality_5_1r_authorization import synthetic_rows, claims, FakeRetriever


@pytest.fixture
def inputs(monkeypatch):
    rows = synthetic_rows()
    payload = claims(rows)
    payload["parent_registry_digest_sha256"] = reg.registry_digest(rows)
    payload["scoring_specification_sha256"] = local.scoring.SCORING_SPEC_SHA256
    pins = {key: payload[key] for key in local.PINS}
    monkeypatch.setattr(local, "PINS", pins)
    return {"classification": "CANDIDATE_HELDOUT", "rows": rows}, payload


@pytest.mark.parametrize("argv", [[], ["--mode", "local-dev-scored"],
    ["--mode", "scored", "--acknowledge-local-dev-silver-evaluation"]])
def test_explicit_invocation_required(argv, monkeypatch):
    monkeypatch.setenv("ACKNOWLEDGE_LOCAL_DEV_SILVER_EVALUATION", "1")
    with pytest.raises(SystemExit):
        local.main(argv)


def test_pinned_valid_synthetic_input(inputs):
    dataset, payload = inputs
    local.validate_inputs(dataset, payload, local.PINS["production_index_identity_sha256"])


@pytest.mark.parametrize("key", list(local.PINS))
def test_identity_tamper(inputs, key):
    dataset, payload = inputs
    payload[key] = "tampered"
    with pytest.raises(bounded.BenchmarkError):
        local.validate_inputs(dataset, payload, local.PINS["production_index_identity_sha256"])


@pytest.mark.parametrize("field,value", [
    ("question_id", "extra-id"), ("question_text", "changed"),
    ("gold_evidence_spans", [{"start": 2, "end": 8}]),
    ("source_evidence_sha256", "changed"), ("expected_behavior", "GUARD_REJECTION"),
    ("evidence_tier", "C"), ("eligibility_status", "QUARANTINED"),
    ("dataset_pool", "PROTECTED_TEST"),
])
def test_row_tamper(inputs, field, value):
    dataset, payload = inputs
    dataset["rows"][0][field] = value
    with pytest.raises(bounded.BenchmarkError):
        local.validate_inputs(dataset, payload, local.PINS["production_index_identity_sha256"])


@pytest.mark.parametrize("mutation", ["extra", "missing", "duplicate", "promote"])
def test_exact_subset(inputs, mutation):
    dataset, payload = inputs
    rows = dataset["rows"]
    if mutation == "extra":
        rows.append({**rows[0], "question_id": "extra"})
    elif mutation == "missing":
        rows.pop(0)
    elif mutation == "duplicate":
        rows.append(copy.deepcopy(rows[0]))
    else:
        rows[-1]["eligibility_status"] = "AUTOMATED_DEV_ELIGIBLE"
    with pytest.raises(bounded.BenchmarkError):
        local.validate_inputs(dataset, payload, local.PINS["production_index_identity_sha256"])


def test_test_index_and_scoring_refused(inputs, monkeypatch):
    dataset, payload = inputs
    with pytest.raises(bounded.BenchmarkError):
        local.validate_inputs(dataset, payload, "different-index")
    dataset["classification"] = "PROTECTED_TEST"
    with pytest.raises(bounded.BenchmarkError):
        local.validate_inputs(dataset, payload, local.PINS["production_index_identity_sha256"])
    dataset["classification"] = "CANDIDATE_HELDOUT"
    monkeypatch.setattr(local.scoring, "SCORING_SPEC_SHA256", "different-scoring")
    with pytest.raises(bounded.BenchmarkError):
        local.validate_inputs(dataset, payload, local.PINS["production_index_identity_sha256"])


def test_local_intent_cannot_enter_signed_runner(tmp_path):
    with pytest.raises(bounded.BenchmarkError, match="VerifiedApproval"):
        bounded.run_bounded_benchmark(rows=[], approval=SimpleNamespace(payload={}),
            retriever=None, contract_fn=None, ledger_dir=tmp_path, repo_root=tmp_path,
            output_dir=tmp_path, allowed_output_root=tmp_path, resource_probe=lambda: {})


def test_output_and_replay(tmp_path, monkeypatch):
    with pytest.raises(bounded.BenchmarkError):
        local.safe_output(tmp_path)
    monkeypatch.setattr(local, "OUTPUT", tmp_path / "out")
    output = local.safe_output(local.OUTPUT)
    local.consume_local(output, {"fixture": True})
    with pytest.raises(bounded.BenchmarkError):
        local.consume_local(output, {"fixture": True})


@pytest.mark.parametrize("cancelled", [False, True])
def test_local_core_scoring_and_cancellation(inputs, tmp_path, cancelled):
    dataset, payload = inputs
    event = threading.Event()
    if cancelled:
        event.set()
    retriever = FakeRetriever()
    result = bounded._run_bounded(rows=dataset["rows"], approval=SimpleNamespace(payload=payload),
        retriever=retriever, contract_fn=lambda _: {"behavior": "GUARD_REJECTION"},
        output_dir=tmp_path, allowed_output_root=tmp_path, resource_probe=lambda: {},
        cancel_event=event, consume=lambda: local.consume_local(tmp_path, payload),
        provenance={"execution_mode": "local-dev-scored", "independent_authentication": False})
    assert "trusted_signer_id" not in result
    assert result["provider_calls"] == 0
    assert result["protected_test_opened"] is False
    assert result["question_counts"]["retrieval_authorized"] == 1
    assert result["question_counts"]["contract_authorized"] == 1
    if cancelled:
        assert result["status"] == "PARTIAL_STOPPED" and retriever.calls == 0
    else:
        assert result["retrieval_metrics"]["passage"]["recall@5"] == 1
        assert result["contract_metrics"]["GUARD_REJECTION"]["rate"] == 1
        assert result["unexpected_backend_calls"] == 0
    assert "synthetic narrative" not in (tmp_path / "retrieval_results.jsonl").read_text()


def test_network_and_production_write_boundary():
    code = '''
import socket
from scripts.run_5_1s_local_dev import install_io_boundary, ROOT
from src.eval.bounded_benchmark import BenchmarkError
install_io_boundary()
for action in (lambda: open(ROOT / 'data/forbidden_5_1s_probe', 'w'),
               lambda: socket.socket().connect(('127.0.0.1', 9))):
    try:
        action()
    except BenchmarkError:
        pass
    else:
        raise AssertionError('boundary failed')
'''
    result = subprocess.run([sys.executable, "-c", code], cwd=local.ROOT, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_no_generation_judge_or_remote_integration():
    source = (local.ROOT / "scripts/run_5_1s_local_dev.py").read_text(encoding="utf-8")
    assert "verify_signed_approval(" not in source
    assert "VerifiedApproval(" not in source
    for path in (local.ROOT / "src/api").rglob("*.py"):
        assert "run_5_1s_local_dev" not in path.read_text(encoding="utf-8")
