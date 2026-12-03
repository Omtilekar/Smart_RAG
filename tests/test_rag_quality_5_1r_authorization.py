"""Synthetic-only tests for Task 5.1r authorization and bounded execution."""

from __future__ import annotations

import base64
import copy
import json
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from src.eval import benchmark_authorization as auth
from src.eval import bounded_benchmark as bounded
from scripts import run_5_1r_benchmark as cli

ROOT = Path(__file__).resolve().parents[1]
FREEZE = ROOT / "reports/rag_quality_freeze_5_1q_final"


def keypair():
    private = Ed25519PrivateKey.generate()
    public_pem = private.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    signer = auth.TrustedSigner("synthetic-owner-1", "SYNTHETIC TEST OWNER", public_pem, "a" * 64)
    return private, signer


def claims(rows=None):
    rows = rows or synthetic_rows()
    eligible = sorted((row for row in rows if row["eligibility_status"] == "AUTOMATED_DEV_ELIGIBLE"),
                      key=lambda row: row["question_id"])
    quarantined = sorted((row for row in rows if row["eligibility_status"] == "QUARANTINED"),
                         key=lambda row: row["question_id"])
    return {
        "project_id": "synthetic-project",
        "parent_dataset_digest_sha256": "1" * 64,
        "freeze_subset_digest_sha256": "2" * 64,
        "scoring_specification_sha256": "3" * 64,
        "production_index_identity_sha256": "4" * 64,
        "authorized_git_checkpoint": "5" * 40,
        "eligible_question_ids_digest_sha256": auth.canonical_digest([row["question_id"] for row in eligible]),
        "quarantined_question_ids_digest_sha256": auth.canonical_digest([row["question_id"] for row in quarantined]),
        "dataset_inventory_counts": {"parent": 3, "eligible": 2, "quarantined": 1},
        "allowed_question_counts": {"total": 2, "tier_b_retrieval": 1, "tier_c_contract": 1, "quarantined": 0},
        "evidence_tier_counts": {"B": 1, "C": 1},
        "execution_policy": {
            "allowed_execution_count": 1, "runtime_mode": "retrieval_only_scored_dev",
            "providers": "NO_GENERATION_NO_JUDGE_NO_CLOUD", "protected_test_authorized": False,
            "quarantined_questions_authorized": False, "index_access": "READ_ONLY",
            "structured_data_access": "READ_ONLY",
            "timeout_policy": "STOP_ISSUING_NO_RETRY_INFLIGHT_NATIVE_CALL_MAY_FINISH",
        },
        "runtime_bounds": {
            "max_questions": 2, "max_retrieval_backend_calls": 1, "max_retries_per_question": 0,
            "max_concurrency": 1, "max_per_question_seconds": 1, "max_total_seconds": 10,
            "max_output_bytes": 100_000,
            "max_process_rss_bytes": 100_000_000,
            "max_gpu_allocated_bytes": 100_000_000,
        },
    }


def envelope(static=None, *, now=None):
    private, signer = keypair()
    current = now or datetime.now(timezone.utc)
    payload = {
        **(static or claims()),
        "approval_id": "synthetic-approval-0001",
        "owner_signer_id": signer.signer_id,
        "issued_at_utc": (current - timedelta(minutes=2)).isoformat(),
        "not_before_utc": (current - timedelta(minutes=1)).isoformat(),
        "expires_at_utc": (current + timedelta(hours=1)).isoformat(),
    }
    signed = {
        "envelope_schema_version": auth.ENVELOPE_SCHEMA_VERSION,
        "algorithm": "Ed25519", "signer_id": signer.signer_id, "payload": payload,
        "signature_base64": base64.b64encode(private.sign(auth.canonical_bytes(payload))).decode("ascii"),
    }
    return signed, signer, private


def verified(rows=None, **payload_updates):
    static = claims(rows)
    for key in tuple(payload_updates):
        if key in static:
            static[key] = payload_updates.pop(key)
    signed, signer, private = envelope(static)
    if payload_updates:
        signed["payload"].update(payload_updates)
        signed["signature_base64"] = base64.b64encode(private.sign(
            auth.canonical_bytes(signed["payload"]))).decode("ascii")
    return auth.verify_signed_approval(signed, signer=signer, expected_static_claims=static)


def synthetic_rows():
    common = {
        "dataset_pool": "B_candidate_heldout", "automated_integrity_passed": True,
        "contamination_status": "CLEAN_AGAINST_AVAILABLE_SOURCES", "source_evidence_sha256": "e" * 64,
    }
    return [
        {**common, "question_id": "fixture-B-001", "question_text": "synthetic narrative",
         "eligibility_status": "AUTOMATED_DEV_ELIGIBLE", "eligibility_reasons": [],
         "evidence_tier": "B", "expected_behavior": "ANSWER_NARRATIVE", "uncertainty_label": "SILVER_FIXTURE",
         "source_provenance": {"source": "synthetic"}, "gold_chunk_ids": ["gold"],
         "gold_evidence_spans": None, "gold_document_ids": ["doc"], "cik": 1, "fiscal_year": 2019,
         "filing_form": "10-K", "category": "B_narrative"},
        {**common, "question_id": "fixture-C-001", "question_text": "synthetic contract",
         "eligibility_status": "AUTOMATED_DEV_ELIGIBLE", "eligibility_reasons": [],
         "evidence_tier": "C", "expected_behavior": "GUARD_REJECTION", "uncertainty_label": "CONTRACT_FIXTURE",
         "source_provenance": {"contract": "synthetic"}, "gold_chunk_ids": None,
         "gold_evidence_spans": None, "gold_document_ids": None, "cik": None, "fiscal_year": None,
         "filing_form": "10-K", "category": "G_adversarial"},
        {**common, "question_id": "fixture-Q-001", "question_text": "synthetic quarantine",
         "eligibility_status": "QUARANTINED", "eligibility_reasons": ["synthetic exclusion"],
         "evidence_tier": "SOURCE_LINKED_EXACT_NOT_TIER_A", "expected_behavior": "ANSWER_EXACT_FACT",
         "uncertainty_label": "NOT_INDEPENDENT", "source_provenance": {"source": "synthetic"},
         "category": "A_exact_fact"},
    ]


def fake_hit():
    return SimpleNamespace(rank=1, chunk_uid="gold", document_id="doc", score=0.9,
                           char_start=0, char_end=20, cik=1, fiscal_year=2019,
                           form_type="10-K", accession=None)


class FakeRetriever:
    def __init__(self, action=None):
        self.calls = 0
        self.action = action

    def retrieve(self, *_args, **_kwargs):
        self.calls += 1
        if self.action:
            return self.action()
        return [fake_hit()]


def run_fixture(tmp_path, *, approval=None, retriever=None, contract_fn=None, cancel=None, output="out",
                resource_probe=None, clock=time.monotonic):
    tmp_path.mkdir(parents=True, exist_ok=True)
    ledger = tmp_path / "ledger"; ledger.mkdir(exist_ok=True)
    root = tmp_path / "outputs"; root.mkdir(exist_ok=True)
    return bounded.run_bounded_benchmark(
        rows=synthetic_rows(), approval=approval or verified(), retriever=retriever or FakeRetriever(),
        contract_fn=contract_fn or (lambda _q: {"behavior": "GUARD_REJECTION", "reason_code": "fixture"}),
        ledger_dir=ledger, repo_root=ROOT, output_dir=root / output, allowed_output_root=root,
        resource_probe=resource_probe or (lambda: {"process_rss_bytes": 0, "gpu_allocated_bytes": 0}),
        cancel_event=cancel, clock=clock,
    )


def test_valid_ed25519_approval_and_real_freeze_claims():
    signed, signer, _ = envelope()
    approval = auth.verify_signed_approval(signed, signer=signer, expected_static_claims=claims())
    assert approval.payload["approval_id"] == "synthetic-approval-0001"
    manifest = json.loads((FREEZE / "freeze_candidate_manifest.json").read_text(encoding="utf-8"))
    real = auth.build_static_claims(
        manifest, git_commit="11513fea1576cf7111321e7fb712776f67d2bdcd",
        passage_rules_sha256=auth.file_sha256(FREEZE / "passage_matching_rules.md"),
        contract_rules_sha256=auth.file_sha256(FREEZE / "contract_scoring_rules.md"),
        implementation_identities={"synthetic.py": "f" * 64},
    )
    assert real["allowed_question_counts"] == {"total": 120, "tier_b_retrieval": 50,
                                               "tier_c_contract": 70, "quarantined": 0}
    assert real["threshold_policy"] == "DESCRIPTIVE_ONLY_NO_QUALITY_GATE"


def test_missing_wrong_and_unknown_signatures_rejected():
    signed, signer, _ = envelope()
    missing = dict(signed); missing.pop("signature_base64")
    with pytest.raises(auth.AuthorizationError, match="fields"):
        auth.verify_signed_approval(missing, signer=signer, expected_static_claims=claims())
    wrong = copy.deepcopy(signed); wrong["signature_base64"] = base64.b64encode(b"x" * 64).decode()
    with pytest.raises(auth.AuthorizationError, match="verification failed"):
        auth.verify_signed_approval(wrong, signer=signer, expected_static_claims=claims())
    other = auth.TrustedSigner("unknown-owner", "UNKNOWN", signer.public_key_pem, "b" * 64)
    with pytest.raises(auth.AuthorizationError, match="not the externally trusted signer"):
        auth.verify_signed_approval(signed, signer=other, expected_static_claims=claims())


@pytest.mark.parametrize("field", [
    "parent_dataset_digest_sha256", "scoring_specification_sha256", "production_index_identity_sha256",
    "authorized_git_checkpoint", "eligible_question_ids_digest_sha256", "quarantined_question_ids_digest_sha256",
    "execution_policy",
])
def test_bound_identity_tampering_rejected(field):
    static = claims()
    signed, signer, private = envelope(static)
    signed["payload"][field] = "0" * len(str(signed["payload"][field]))
    signed["signature_base64"] = base64.b64encode(private.sign(auth.canonical_bytes(signed["payload"]))).decode()
    with pytest.raises(auth.AuthorizationError, match=field):
        auth.verify_signed_approval(signed, signer=signer, expected_static_claims=static)


def test_expired_approval_and_modified_payload_rejected():
    now = datetime.now(timezone.utc)
    signed, signer, _ = envelope(now=now - timedelta(hours=2))
    with pytest.raises(auth.AuthorizationError, match="expired"):
        auth.verify_signed_approval(signed, signer=signer, expected_static_claims=claims(), now=now)
    signed, signer, _ = envelope()
    signed["payload"]["project_id"] = "tampered"
    with pytest.raises(auth.AuthorizationError, match="project_id"):
        auth.verify_signed_approval(signed, signer=signer, expected_static_claims=claims())


def test_external_trust_registry_requires_path_and_digest(tmp_path):
    _, signer = keypair()
    registry = tmp_path / "trusted.json"
    registry.write_text(json.dumps({
        "schema_version": auth.TRUST_REGISTRY_SCHEMA_VERSION,
        "signers": {signer.signer_id: {"status": "ACTIVE", "algorithm": "Ed25519",
                    "owner_identity": signer.owner_identity, "public_key_pem": signer.public_key_pem.decode()}},
    }), encoding="utf-8")
    loaded = auth.load_trusted_signer(registry, expected_registry_sha256=auth.file_sha256(registry),
                                      signer_id=signer.signer_id, repo_root=ROOT)
    assert loaded.owner_identity == "SYNTHETIC TEST OWNER"
    with pytest.raises(auth.AuthorizationError, match="digest mismatch"):
        auth.load_trusted_signer(registry, expected_registry_sha256="0" * 64,
                                 signer_id=signer.signer_id, repo_root=ROOT)


def test_bounded_run_metrics_denominators_and_outputs(tmp_path):
    retriever = FakeRetriever()
    result = run_fixture(tmp_path, retriever=retriever)
    assert retriever.calls == 1 and result["retrieval_backend_calls"] == 1
    assert result["retrieval_metrics"]["passage"]["recall@5"] == 1.0
    assert result["contract_metrics"]["GUARD_REJECTION"] == {"n": 1, "correct": 1, "rate": 1.0}
    assert result["mandatory_zero_backend"] == {"n": 1, "compliant": 1}
    assert result["question_counts"]["retrieval_executed"] == 1
    out = tmp_path / "outputs/out"
    assert {path.name for path in out.iterdir()} == {
        "retrieval_results.jsonl", "contract_results.jsonl", "run_manifest.json",
    }
    output_text = (out / "retrieval_results.jsonl").read_text(encoding="utf-8")
    assert "synthetic narrative" not in output_text and '"question_text_logged":false' in output_text


def test_replay_wrong_scope_and_unsafe_output_rejected(tmp_path):
    approval = verified()
    run_fixture(tmp_path, approval=approval, output="first")
    with pytest.raises(auth.AuthorizationError, match="replay"):
        run_fixture(tmp_path, approval=approval, output="second")
    ledger = tmp_path / "new-ledger"; ledger.mkdir()
    allowed = tmp_path / "allowed"; allowed.mkdir()
    with pytest.raises(bounded.BenchmarkError, match="outside"):
        bounded.run_bounded_benchmark(
            rows=synthetic_rows(), approval=verified(), retriever=FakeRetriever(),
            contract_fn=lambda _q: {"behavior": "GUARD_REJECTION"}, ledger_dir=ledger,
            repo_root=ROOT, output_dir=tmp_path / "escape", allowed_output_root=allowed,
            resource_probe=lambda: {"process_rss_bytes": 0, "gpu_allocated_bytes": 0},
        )
    changed = synthetic_rows(); changed[0]["question_id"] = "fixture-B-tampered"
    with pytest.raises(bounded.BenchmarkError, match="eligible question-ID"):
        bounded.run_bounded_benchmark(
            rows=changed, approval=verified(), retriever=FakeRetriever(),
            contract_fn=lambda _q: {"behavior": "GUARD_REJECTION"}, ledger_dir=ledger,
            repo_root=ROOT, output_dir=allowed / "changed", allowed_output_root=allowed,
            resource_probe=lambda: {"process_rss_bytes": 0, "gpu_allocated_bytes": 0},
        )


def test_timeout_failure_accounting_and_cancellation(tmp_path):
    slow = FakeRetriever(action=lambda: (time.sleep(0.03), [fake_hit()])[1])
    approval = verified(runtime_bounds={**claims()["runtime_bounds"], "max_per_question_seconds": 0.001})
    result = run_fixture(tmp_path / "timeout", approval=approval, retriever=slow)
    assert result["status"] == "PARTIAL_STOPPED" and result["stop_reason"] == "PER_QUESTION_TIMEOUT"
    assert result["question_counts"] == {"retrieval_authorized": 1, "retrieval_executed": 1,
                                         "contract_authorized": 1, "contract_executed": 0}

    event = threading.Event(); event.set()
    cancelled_retriever = FakeRetriever()
    result = run_fixture(tmp_path / "cancel", approval=verified(approval_id="synthetic-approval-cancel"),
                         retriever=cancelled_retriever, cancel=event)
    assert result["stop_reason"] == "CANCELLED" and cancelled_retriever.calls == 0


def test_per_question_error_is_recorded_without_retry(tmp_path):
    retriever = FakeRetriever(action=lambda: (_ for _ in ()).throw(RuntimeError("synthetic")))
    result = run_fixture(tmp_path, retriever=retriever)
    assert retriever.calls == 1 and result["question_counts"]["retrieval_executed"] == 1
    record = json.loads((tmp_path / "outputs/out/retrieval_results.jsonl").read_text().splitlines()[0])
    assert record["status"] == "ERROR" and record["error"] == "RuntimeError" and record["backend_calls"] == 1


def test_resource_bound_fails_before_backend_and_consumption(tmp_path):
    retriever = FakeRetriever()
    with pytest.raises(bounded.BenchmarkError, match="resource bound already exceeded"):
        run_fixture(tmp_path, retriever=retriever,
                    resource_probe=lambda: {"process_rss_bytes": 100_000_001, "gpu_allocated_bytes": 0})
    assert retriever.calls == 0 and not any((tmp_path / "ledger").iterdir())


def test_total_runtime_bound_stops_before_backend(tmp_path):
    ticks = iter((0.0, 11.0))
    retriever = FakeRetriever()
    result = run_fixture(tmp_path, retriever=retriever, clock=lambda: next(ticks))
    assert result["stop_reason"] == "TOTAL_TIMEOUT" and retriever.calls == 0


def test_no_provider_or_test_loader_and_read_only_contract_source():
    runner_source = (ROOT / "src/eval/bounded_benchmark.py").read_text(encoding="utf-8")
    script_source = (ROOT / "scripts/run_5_1r_benchmark.py").read_text(encoding="utf-8")
    assert not any(token in runner_source + script_source for token in (
        "openai", "anthropic", "ollama", "load_test_set", "src.eval.test_access",
    ))
    assert "read_only=True" in script_source
    assert "max_concurrency\": 1" not in runner_source  # bound comes only from the authenticated payload


@pytest.mark.parametrize(("guard_allowed", "reason", "years", "concepts", "action", "expected"), [
    (False, "prompt_injection_detected", (), (), "filter", "GUARD_REJECTION"),
    (True, "scope_company_ambiguous", (), (), "refuse", "CLARIFICATION_REQUIRED"),
    (True, "scope_fiscal_year_unsupported", (1990,), (), "refuse", "OUT_OF_CORPUS"),
    (True, "scope_multi_value_unsupported", (2019,), (), "refuse", "GUARD_REJECTION"),
    (True, "filtered_cik", (), ("Assets",), "filter", "CLARIFICATION_REQUIRED"),
    (True, "filtered_cik_fy", (2019,), (), "filter", "RETRIEVAL_PERMITTED"),
])
def test_contract_evaluator_maps_actual_guard_and_scope_codes(
        monkeypatch, guard_allowed, reason, years, concepts, action, expected):
    class Connection:
        def close(self): pass
    understanding = SimpleNamespace(fiscal_years=years, xbrl_concepts=concepts)
    policy = SimpleNamespace(
        understanding=lambda _q: understanding,
        decide=lambda _q: SimpleNamespace(action=action, reason_code=reason if action == "refuse" else None,
                                           label=reason),
    )
    monkeypatch.setattr(cli.duckdb, "connect", lambda *_a, **kw: Connection() if kw.get("read_only") is True else None)
    monkeypatch.setattr(cli, "get_storage", lambda: SimpleNamespace(xbrl_db=Path("synthetic.duckdb")))
    monkeypatch.setattr(cli, "build_production_gazetteer", lambda _con: object())
    monkeypatch.setattr(cli, "get_registry", lambda: object())
    monkeypatch.setattr(cli, "QueryUnderstandingExtractor", lambda *_a, **_kw: object())
    monkeypatch.setattr(cli, "ScopePolicy", lambda *_a, **_kw: policy)
    monkeypatch.setattr(cli, "get_settings", lambda: SimpleNamespace(input_guard_max_length=1000))
    monkeypatch.setattr(cli, "check_input", lambda *_a, **_kw: SimpleNamespace(
        allowed=guard_allowed, reason_code=None if guard_allowed else reason))
    assert cli._contract_evaluator()("synthetic question")["behavior"] == expected
