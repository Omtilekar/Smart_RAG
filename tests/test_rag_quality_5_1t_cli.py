from types import SimpleNamespace

import pytest

from scripts import run_5_1t_local_dev as cli
from test_rag_quality_5_1r_authorization import synthetic_rows, claims, FakeRetriever

ARGS = ["--mode", "local-dev-scored", "--acknowledge-local-dev-silver-evaluation", "--new-run"]


@pytest.mark.parametrize("args", [[], ARGS[:-1], ARGS + ["--preflight-only"],
    ["--mode", "local-dev-scored", "--new-run"]])
def test_explicit_new_run_only(args):
    with pytest.raises(SystemExit): cli.main(args)


@pytest.mark.parametrize("startup_failure", [False, True])
def test_synthetic_cli_single_attempt_and_finalization(tmp_path, monkeypatch, startup_failure):
    monkeypatch.setattr(cli, "OUTPUT", tmp_path / "outputs")
    monkeypatch.setattr(cli, "LEDGER", tmp_path / "ledger")
    monkeypatch.setattr(cli, "HISTORICAL_PINS", {})
    monkeypatch.setattr(cli.local, "store_inventory", lambda: {})
    formal = SimpleNamespace(_resource_usage=lambda: {},
        _contract_evaluator=lambda: lambda _: {"behavior": "GUARD_REJECTION"})
    monkeypatch.setattr(cli, "preflight", lambda: ({"rows": synthetic_rows()}, claims(), {},
        {"index_path": str(tmp_path / "synthetic-index")}, formal))
    retriever = FakeRetriever()
    def open_retriever(_, *, read_only=False):
        assert read_only is True
        if startup_failure: raise RuntimeError("synthetic setup failure")
        return retriever
    monkeypatch.setattr(cli.local.scoring, "open_live_production_retriever", open_retriever)
    monkeypatch.setattr(cli, "allow_existing_lancedb_noop", lambda *a, **k: __import__('contextlib').nullcontext())
    assert cli.main(ARGS) == (2 if startup_failure else 0)
    run = next(p.name for p in cli.LEDGER.iterdir() if p.is_dir())
    with cli.Ledger(cli.LEDGER) as ledger:
        assert [e["state"] for e in ledger.events(run)] == [
            "CREATED", "RUNNING", "FAILED" if startup_failure else "COMPLETED"]
    assert retriever.calls == (0 if startup_failure else 1)
    assert cli.main(ARGS) == 2
    assert retriever.calls == (0 if startup_failure else 1)


def test_preflight_only_never_consumes(tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "OUTPUT", tmp_path / "outputs")
    monkeypatch.setattr(cli, "LEDGER", tmp_path / "ledger")
    monkeypatch.setattr(cli, "preflight", lambda: ({}, {}, {}, {}, None))
    assert cli.main(ARGS[:-1] + ["--preflight-only"]) == 0
    assert not cli.LEDGER.exists()
