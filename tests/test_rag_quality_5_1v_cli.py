from types import SimpleNamespace

from scripts import run_5_1v_local_dev as cli
from test_rag_quality_5_1r_authorization import synthetic_rows, claims, FakeRetriever

ARGS = ["--mode", "local-dev-scored", "--acknowledge-local-dev-silver-evaluation", "--new-run"]


def test_startup_failure_does_not_consume_receipt(tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "OUTPUT", tmp_path / "output")
    monkeypatch.setattr(cli, "LEDGER", tmp_path / "ledger")
    def failed_preflight():
        raise ImportError("synthetic model startup failure")
    monkeypatch.setattr(cli, "preflight", failed_preflight)
    assert cli.main(ARGS) == 2
    assert not cli.LEDGER.exists()


def test_verified_retriever_is_reused_for_run(tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "OUTPUT", tmp_path / "output")
    monkeypatch.setattr(cli, "LEDGER", tmp_path / "ledger")
    monkeypatch.setattr(cli, "HISTORICAL_PINS", {})
    monkeypatch.setattr(cli.local, "store_inventory", lambda: {})
    retriever = FakeRetriever()
    formal = SimpleNamespace(_resource_usage=lambda: {},
        _contract_evaluator=lambda: lambda _: {"behavior": "GUARD_REJECTION"})
    monkeypatch.setattr(cli, "preflight", lambda: ({"rows": synthetic_rows()}, claims(), {}, {}, formal, retriever))
    assert cli.main(ARGS) == 0
    assert retriever.calls == 1
    run = next(p.name for p in cli.LEDGER.iterdir() if p.is_dir())
    with cli.Ledger(cli.LEDGER) as ledger:
        assert [event["state"] for event in ledger.events(run)] == ["CREATED", "RUNNING", "COMPLETED"]
