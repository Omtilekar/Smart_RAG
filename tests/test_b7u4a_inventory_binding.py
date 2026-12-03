"""B7u4a - the dense inventory is bound to the RUNNING index by identity, table version AND live row count; anything else is `unverified`, never `absent`/`present`.

Unit level (fakes). The real-index evidence is `scripts/b7u4a_real_index_binding.py` / `results/group3_b7u4a_real_index_binding.json`; the opt-in test at the bottom
re-runs the real binding when RUN_B7U4A_REAL=1. Developer-authored; not independent."""

from __future__ import annotations

import os
import types
from pathlib import Path

import pytest

import src.api.app as app_module
from src.api import workbench_catalogue as wc
from tests.test_b7u4_workbench_contract import IDENT, VERSION, catalogue_doc, inventory_doc

REPO = Path(__file__).resolve().parents[1]
ROWS = 1  # inventory_doc() declares row_count_manifest == 1


def make(probe_result, idoc=None):
    return wc.WorkbenchCatalogue.from_documents(catalogue_doc(extra_ciks=(9001,)), idoc if idoc is not None else inventory_doc(), identity_probe=lambda: probe_result)


def good(**kw):
    return {"index_identity_hash": IDENT, "table_version": VERSION, "row_count": ROWS, **kw}


def test_matching_identity_version_and_row_count_is_fresh():
    w = make(good())
    assert w.inventory_fresh and w.coverage(111, 2019)["dense"]["fy_state"] == "present"


@pytest.mark.parametrize("label,probe", [("row count differs", good(row_count=ROWS + 1)), ("row count unavailable", good(row_count=None)),
                                          ("row count lower", good(row_count=0))])
def test_a_live_row_count_that_is_missing_or_different_makes_every_dense_state_unverified(label, probe):
    w = make(probe)
    assert not w.inventory_fresh and any("row count" in r for r in w.identity()["inventory"]["reasons"]), label
    for cik, fy in ((111, 2019), (111, 2017), (700, 2019), (9001, None)):
        d = w.coverage(cik, fy)["dense"]
        assert d["cik_state"] == "unverified" and d["indexed_chunks"] is None, (label, cik, fy)


def test_an_inventory_without_a_row_count_cannot_be_bound_when_the_running_side_reports_one():
    doc = inventory_doc()
    doc.pop("row_count_manifest")
    w = make(good(), doc)
    assert not w.inventory_fresh and any("row count" in r for r in w.identity()["inventory"]["reasons"])


def test_a_probe_that_reports_no_row_count_key_is_the_documented_fake_probe_path():
    """Fakes used by earlier tests return only identity+version; the REAL probe always returns the key (None when unreadable), so this path cannot be reached in production."""
    w = make({"index_identity_hash": IDENT, "table_version": VERSION})
    assert w.inventory_fresh


class T:
    def __init__(self, version=56, count=10_487_096, boom=None):
        self.version, self._c, self._boom = version, count, boom

    def count_rows(self):
        if self._boom:
            raise OSError("unreachable")
        return self._c


def deps(table, ident="a" * 64):
    return types.SimpleNamespace(dense_runtime={"dense_index_identity_hash": ident} if ident else {}, _lancedb_table=table)


def test_real_probe_reports_identity_version_and_live_row_count():
    assert app_module._running_index_identity(deps(T())) == {"index_identity_hash": "a" * 64, "table_version": 56, "row_count": 10_487_096}


@pytest.mark.parametrize("d", [deps(None), deps(T(), ident=None), types.SimpleNamespace(), deps(types.SimpleNamespace())])
def test_real_probe_returns_none_when_identity_or_version_cannot_be_established(d):
    assert app_module._running_index_identity(d) is None


def test_real_probe_reports_an_unreadable_row_count_as_none_so_the_binding_fails_closed():
    p = app_module._running_index_identity(deps(T(boom=True)))
    assert p is not None and p["row_count"] is None
    assert not make(p).inventory_fresh


def test_probe_with_a_raising_version_is_unverifiable_not_a_crash():
    class B:
        @property
        def version(self):
            raise OSError("x")
    assert app_module._running_index_identity(deps(B())) is None


@pytest.mark.skipif(os.environ.get("RUN_B7U4A_REAL") != "1", reason="set RUN_B7U4A_REAL=1 to start the real app against the real local index (read-only, ~3 min)")
def test_real_index_binding_matrix_passes():
    import subprocess
    import sys
    out = subprocess.run([sys.executable, "scripts/b7u4a_real_index_binding.py"], cwd=REPO, capture_output=True, text=True, timeout=900)
    assert out.returncode == 0, out.stdout[-1500:]
