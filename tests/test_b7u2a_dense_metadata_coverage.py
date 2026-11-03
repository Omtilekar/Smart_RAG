"""Group 3 Task 4.B7u2a - bounded dense (cik, fiscal_year) inventory. Synthetic in-memory sources only:
no LanceDB, no 10.5M-row index, no model, no network."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
import pytest

from src.eval import dense_metadata_coverage as dm

REPO = Path(__file__).resolve().parents[1]


def addr(frag, start, n):
    return (np.int64(frag) << 32) | np.arange(start, start + n, dtype=np.int64)


def batch(rows, frag=0, start=0, **kw):
    """rows: list of (cik, fy); None means null."""
    cik = np.array([0 if r[0] is None else r[0] for r in rows], dtype=np.int64)
    fy = np.array([0 if r[1] is None else r[1] for r in rows], dtype=np.int32)
    return dm.ProjectedBatch(cik=cik, fiscal_year=fy, rowaddr=addr(frag, start, len(rows)),
                             cik_valid=np.array([r[0] is not None for r in rows]),
                             fy_valid=np.array([r[1] is not None for r in rows]), **kw)


class FakeSource:
    def __init__(self, frags, *, count=None, versions=("v1", "v1"), fps=("f", "f"), n_frag=None, boom=None):
        self.frags, self._vs, self._fs = frags, list(versions), list(fps)
        self.total = sum(len(f) for f in frags)
        self._count, self._n, self.boom = self.total if count is None else count, len(frags) if n_frag is None else n_frag, boom
        self.requested, self.scans = [], 0

    def version(self): return self._vs.pop(0)
    def fingerprint(self): return self._fs.pop(0)
    def row_count(self): return self._count
    def num_fragments(self): return self._n

    def probe(self, n):
        self.requested.append(("probe", dm.ALLOWED_COLUMNS))
        return batch(self.frags[0][:n] if self.frags else [], 0, 0)

    def scan(self, batch_size):
        self.scans += 1
        self.requested.append(("scan", dm.ALLOWED_COLUMNS))
        for fid, rows in enumerate(self.frags):
            for i in range(0, len(rows), batch_size):
                if self.boom and self.boom(fid, i):
                    raise self.boom(fid, i)
                yield batch(rows[i:i + batch_size], fid, i)


def guard(**kw):
    t = iter(range(0, 10_000))
    base = dict(baseline_rss=0, started=0.0, rss_fn=lambda: 10, clock=lambda: 0.0)
    base.update(kw)
    return dm.Guard(**base)


def run(frags, **kw):
    src = FakeSource(frags, **{k: kw.pop(k) for k in list(kw) if k in ("count", "versions", "fps", "n_frag", "boom")})
    exp = kw.pop("expected", src.total)
    return dm.scan_inventory(src, guard=kw.pop("g", guard()), expected_rows=exp, batch_size=kw.pop("bs", 3)), src


F0 = [(100, 1995), (100, 1995), (100, 1996), (200, 2000)]
F1 = [(200, 2000), (300, 2020)]


# ----------------------------------------------------------------- complete inventory
def test_small_complete_inventory_exact_counts():
    r, _ = run([F0, F1])
    assert r.complete and r.reason is None and r.acc.rows == 6
    assert dict(r.acc.pairs) == {(100, 1995): 2, (100, 1996): 1, (200, 2000): 2, (300, 2020): 1}
    assert {c: sum(y.values()) for c, y in dm.cik_year_map(r).items()} == {100: 3, 200: 2, 300: 1}
    assert r.acc.fragment_rows == {0: 4, 1: 2} and dict(r.acc.year_rows) == {1995: 2, 1996: 1, 2000: 2, 2020: 1}


def test_empty_index_is_not_complete_and_has_no_absence():
    r, _ = run([], expected=0)
    assert not r.complete and dm.pair_state(r, 1, 1995) == "unverified"


def test_duplicates_count_rows_but_not_distinct_membership():
    r, _ = run([[(5, 2001)] * 7])
    assert r.acc.rows == 7 and len(r.acc.pairs) == 1 and r.acc.pairs[(5, 2001)] == 7 and r.complete


def test_cik_present_in_one_year_does_not_imply_another_year():
    r, _ = run([F0, F1])
    assert dm.pair_state(r, 100, 1995) == "present"
    assert dm.pair_state(r, 100, 2000) == "absent"          # complete enumeration: not indexed for that FY
    assert dm.cik_state(r, 100) == "present" and dm.cik_state(r, 999) == "absent"


def test_batch_size_does_not_change_the_inventory():
    a, _ = run([F0, F1], bs=1)
    b, _ = run([F0, F1], bs=25_000)
    assert a.acc.pairs == b.acc.pairs and a.acc.fragment_rows == b.acc.fragment_rows


# ----------------------------------------------------------------- incomplete / unsafe scans
@pytest.mark.parametrize("kw", [
    {"count": 99},                                   # wrong total
    {"versions": ("v1", "v2")},                      # table version changed
    {"fps": ("f", "g")},                             # file fingerprint changed
    {"n_frag": 3},                                   # fewer fragments observed than table stats
])
def test_identity_or_total_problems_make_the_run_incomplete_with_no_absent(kw):
    r, _ = run([F0, F1], **kw)
    assert not r.complete and r.reason
    assert dm.pair_state(r, 100, 2000) == "unverified" and dm.cik_state(r, 999) == "unverified"
    assert dm.pair_state(r, 100, 1995) == "present"          # observed is still present
    assert dm.compare_with_xbrl(r, [100, 999])["xbrl_only"] is None


def test_expected_rows_mismatch():
    r, _ = run([F0, F1], expected=7)
    assert not r.complete and "expected" in r.reason


def test_interrupted_scan_returns_partial():
    r, _ = run([F0, F1], boom=lambda f, i: KeyboardInterrupt() if f == 1 else None)
    assert not r.complete and "interrupted" in r.reason and r.acc.rows == 4


def test_skipped_row_is_detected():
    class Skipper(FakeSource):
        def scan(self, bs):
            yield batch(F0[:2], 0, 0)
            yield batch(F0[2:], 0, 3)           # offset 2 skipped
    r = dm.scan_inventory(Skipper([F0]), guard=guard(), expected_rows=4, batch_size=25)
    assert not r.complete and "discontinuity" in r.reason


def test_duplicated_row_address_is_detected():
    class Dup(FakeSource):
        def scan(self, bs):
            yield batch(F0[:2], 0, 0)
            yield batch(F0[1:3], 0, 1)          # offset 1 repeated
    r = dm.scan_inventory(Dup([F0]), guard=guard(), expected_rows=3, batch_size=25)
    assert not r.complete and "discontinuity" in r.reason


def test_out_of_order_fragments_are_detected():
    class Ooo(FakeSource):
        def scan(self, bs):
            yield batch(F1, 1, 0)
            yield batch(F0, 0, 0)
    r = dm.scan_inventory(Ooo([F0, F1]), guard=guard(), expected_rows=6, batch_size=25)
    assert not r.complete


def test_first_row_must_start_at_offset_zero():
    class Late(FakeSource):
        def scan(self, bs):
            yield batch(F0, 0, 5)
    assert not dm.scan_inventory(Late([F0]), guard=guard(), expected_rows=4, batch_size=25).complete


# ----------------------------------------------------------------- anomalies / types
def test_value_anomalies_are_counted_and_excluded_from_inventory():
    rows = [(None, 2000), (100, None), (-5, 2000), (0, 2000), (10**12, 2000), (100, 1900), (100, 2021), (100, 2000)]
    r, _ = run([rows], bs=25)
    assert r.complete and r.acc.rows == 8 and dict(r.acc.pairs) == {(100, 2000): 1}
    a = r.acc.anomalies
    assert a["null_cik"] == 1 and a["null_fiscal_year"] == 1 and a["nonpositive_or_oversized_cik"] == 3
    assert a["fiscal_year_outside_contract_window"] == 2 and a["rows_excluded_from_inventory"] == 7


@pytest.mark.parametrize("ct,ft", [("double", "int32"), ("string", "int32"), ("bool", "int32"), ("int64", "double"),
                                   ("int64", "string"), ("int64", "bool"), ("int32", "int32")])
def test_wrong_physical_types_abort(ct, ft):
    class Typed(FakeSource):
        def scan(self, bs):
            yield batch(F0, 0, 0, cik_type=ct, fy_type=ft)
    r = dm.scan_inventory(Typed([F0]), guard=guard(), expected_rows=4, batch_size=25)
    assert not r.complete and "physical types" in r.reason and r.acc.rows == 0


def test_malformed_batches_abort():
    class Bad(FakeSource):
        def scan(self, bs):
            b = batch(F0, 0, 0)
            b.fiscal_year = b.fiscal_year[:2]
            yield b
    assert "mismatch" in dm.scan_inventory(Bad([F0]), guard=guard(), expected_rows=4, batch_size=25).reason

    class NoAddr(FakeSource):
        def scan(self, bs):
            b = batch(F0, 0, 0)
            b.rowaddr = None
            yield b
    assert not dm.scan_inventory(NoAddr([F0]), guard=guard(), expected_rows=4, batch_size=25).complete


def test_nan_float_values_cannot_reach_the_inventory():
    # a float column is rejected by the physical-type check; NaN can never be coerced to an int key
    class Floaty(FakeSource):
        def scan(self, bs):
            b = batch(F0, 0, 0, cik_type="double")
            b.cik = np.array([np.nan] * 4)
            yield b
    r = dm.scan_inventory(Floaty([F0]), guard=guard(), expected_rows=4, batch_size=25)
    assert not r.complete and not r.acc.pairs


# ----------------------------------------------------------------- projection / ceilings
def test_projection_allow_list():
    assert dm.check_projection(["cik", "fiscal_year"]) == ("cik", "fiscal_year")
    for bad in (["cik", "fiscal_year", "vector"], ["text"], ["cik"], ["fiscal_year", "cik"], ["*"], []):
        with pytest.raises(dm.ProjectionError):
            dm.check_projection(bad)


def test_source_only_ever_requests_the_allowed_columns():
    r, src = run([F0, F1])
    assert src.requested and all(cols == ("cik", "fiscal_year") for _k, cols in src.requested) and src.scans == 1


@pytest.mark.parametrize("n", [0, -1, 25_001, True, 2.5, "10"])
def test_batch_ceiling(n):
    with pytest.raises(ValueError):
        dm.check_batch_size(n)
    assert dm.check_batch_size(25_000) == 25_000


def test_oversized_probe_or_batch_aborts():
    class Big(FakeSource):
        def probe(self, n):
            return batch(F0 * 1000, 0, 0)
    r = dm.scan_inventory(Big([F0]), guard=guard(), expected_rows=4, batch_size=25)
    assert not r.complete and "first-batch" in r.reason

    class Over(FakeSource):
        def scan(self, bs):
            yield batch(F0, 0, 0)               # 4 rows > batch_size 3
    assert "larger than the requested" in dm.scan_inventory(Over([F0]), guard=guard(), expected_rows=4, batch_size=3).reason


def test_rss_and_time_aborts_leave_a_safe_partial():
    rss = iter([0, 0, 2 * 2**30])               # 2 GiB increment on the 3rd check
    r, _ = run([F0, F1], g=guard(rss_fn=lambda: next(rss), inc_limit=2**30), bs=1)
    assert not r.complete and "RSS increment" in r.reason and dm.pair_state(r, 1, 1) == "unverified"
    r, _ = run([F0], g=guard(rss_fn=lambda: 4 * 2**30, inc_limit=8 * 2**30))
    assert not r.complete and "absolute RSS" in r.reason
    ticks = iter(range(0, 100))
    r, _ = run([F0, F1], g=guard(clock=lambda: next(ticks) * 1000.0, time_limit_s=1500), bs=1)
    assert not r.complete and "time ceiling" in r.reason


def test_pair_cardinality_guard(monkeypatch):
    monkeypatch.setattr(dm, "MAX_PAIRS", 2)
    r, _ = run([F0, F1])
    assert not r.complete and "cardinality" in r.reason


def test_progress_is_recorded(monkeypatch):
    monkeypatch.setattr(dm, "PROGRESS_EVERY", 2)
    msgs = []
    src = FakeSource([F0, F1])
    r = dm.scan_inventory(src, guard=guard(), expected_rows=6, batch_size=2, log=msgs.append)
    assert r.progress and msgs and r.peak_rss_increment >= 0


# ----------------------------------------------------------------- XBRL comparison
def test_dense_only_and_xbrl_only_comparison():
    r, _ = run([F0, F1])
    c = dm.compare_with_xbrl(r, [100, 200, 777, 888])
    assert c["dense_distinct_ciks"] == 3 and c["intersection"] == 2 and c["dense_only_unidentified"] == 1
    assert c["xbrl_only"] == 2 and c["xbrl_only_state"] == "absent_from_complete_inventory"
    assert "name" not in json.dumps(c).lower()


# ----------------------------------------------------------------- outputs
def test_inventory_doc_is_sorted_deterministic_and_checksummed():
    r1, _ = run([F0, F1])
    r2, _ = run([F0, F1], bs=1)
    d1, d2 = dm.inventory_doc(r1, {"x": 1}), dm.inventory_doc(r2, {"x": 1})
    assert d1 == d2 and d1["pairs"] == sorted(d1["pairs"]) and len(d1["pairs_sha256"]) == 64 and d1["complete"] is True


def test_atomic_write_and_no_tmp_left(tmp_path):
    r, _ = run([F0, F1])
    p = dm.write_json_atomic(tmp_path / "inv.json", dm.inventory_doc(r, {}))
    assert p.name == "inv.json" and json.loads(p.read_text())["complete"] is True and not list(tmp_path.glob("*.tmp"))


def test_partial_inventory_never_overwrites_a_complete_one(tmp_path):
    good, _ = run([F0, F1])
    path = tmp_path / "inv.json"
    dm.write_json_atomic(path, dm.inventory_doc(good, {}))
    before = path.read_bytes()
    bad, _ = run([F0, F1], count=1)
    out = dm.write_json_atomic(path, dm.inventory_doc(bad, {}))
    assert out.name == "inv.partial.json" and path.read_bytes() == before
    assert json.loads(out.read_text())["complete"] is False


def test_a_different_complete_inventory_needs_explicit_versioning(tmp_path):
    a, _ = run([F0, F1])
    b, _ = run([F0])
    path = tmp_path / "inv.json"
    dm.write_json_atomic(path, dm.inventory_doc(a, {}))
    dm.write_json_atomic(path, dm.inventory_doc(a, {}))             # identical rewrite is idempotent
    with pytest.raises(FileExistsError):
        dm.write_json_atomic(path, dm.inventory_doc(b, {}))
    dm.write_json_atomic(path, dm.inventory_doc(b, {}), allow_replace_complete=True)


def test_repeatable_results():
    a, _ = run([F0, F1])
    b, _ = run([F0, F1])
    assert (a.acc.pairs, a.acc.fragment_rows, a.complete) == (b.acc.pairs, b.acc.fragment_rows, b.complete)


# ----------------------------------------------------------------- isolation / no mutation
def test_module_is_offline_and_not_imported_by_live_code():
    for folder in ("api", "generation", "retrieval", "router"):
        for p in (REPO / "src" / folder).glob("*.py"):
            t = p.read_text(encoding="utf-8")
            assert "dense_metadata_coverage" not in t, p.name           # the ENUMERATOR is never live code
            # B7u4 reads the finished inventory FILE (read-only); only the app's path constant names it (B7u4a audit: workbench_catalogue.py never did, so the earlier,
            # broader allow-list was tightened). The exact set is also pinned over the whole src/ tree in tests/test_b7u4a_isolation.py.
            assert "dense_coverage_inventory" not in t or p.name == "app.py", p.name
    src = (REPO / "src" / "eval" / "dense_metadata_coverage.py").read_text(encoding="utf-8")
    assert not re.search(r"^\s*(import|from)\s+(lancedb|requests|httpx|urllib|socket|torch|transformers)\b", src, re.M)


def test_script_cannot_write_to_the_index_or_select_other_columns():
    s = (REPO / "scripts" / "verify_group3_dense_metadata_coverage.py").read_text(encoding="utf-8")
    for forbidden in (".add(", ".delete(", ".optimize(", ".compact", ".cleanup_old", ".create_index", ".merge", ".update(",
                      ".to_pandas", ".to_list(", ".to_arrow(", "\"vector\"", "\"text\"", "encode_queries", "SentenceTransformer"):
        assert forbidden not in s, forbidden


def test_protected_outputs_are_not_in_write_targets():
    s = (REPO / "scripts" / "verify_group3_dense_metadata_coverage.py").read_text(encoding="utf-8")
    outs = re.findall(r'^OUT_\w+ = REPO_ROOT / "(\w+)" / "([^"]+)"', s, re.M)
    assert outs and all(re.match(r"group3_(b7u2a|dense_coverage)", n) for _d, n in outs)
