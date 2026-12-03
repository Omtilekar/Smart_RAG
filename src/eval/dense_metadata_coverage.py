"""Group 3 Task 4.B7u2a - pure helpers for the bounded dense (cik, fiscal_year) inventory.

Offline only: nothing under src/api, src/generation, src/retrieval or the live router imports
this module. It never touches vectors or text: `ALLOWED_COLUMNS` is the single projection
allow-list and `ProjectionError` is raised for anything else before a query is built.

A source is any object with:
    num_fragments() -> int
    row_count() -> int
    version() -> int | str
    fingerprint() -> str
    probe(n) -> ProjectedBatch                  # one small (<= FIRST_BATCH rows) batch
    scan(batch_size) -> iterable of ProjectedBatch   # ONE sequential pass over the whole table
(`fragment_ids()` is deliberately not used: LanceDB 0.37 silently ignores it for plain scans.)
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

ALLOWED_COLUMNS = ("cik", "fiscal_year")
FY_WINDOW = (1993, 2020)
MAX_BATCH = 25_000
FIRST_BATCH = 2_000
MAX_PAIRS = 5_000_000
RSS_INCREMENT_LIMIT = int(1.5 * 2**30)
RSS_ABSOLUTE_LIMIT = 3 * 2**30
TIME_LIMIT_S = 45 * 60
PROGRESS_EVERY = 100_000
MAX_CIK = 9_999_999_999


class ProjectionError(ValueError):
    """A column outside the cik/fiscal_year allow-list was requested."""


class ScanAbort(RuntimeError):
    """Scan stopped (ceiling, bad batch, identity change); the partial result stays valid but incomplete."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


def check_projection(columns) -> tuple[str, ...]:
    cols = tuple(columns)
    if cols != ALLOWED_COLUMNS:
        raise ProjectionError(f"projection must be exactly {ALLOWED_COLUMNS}, got {cols!r}")
    return cols


def check_batch_size(n) -> int:
    if isinstance(n, bool) or not isinstance(n, int) or n <= 0 or n > MAX_BATCH:
        raise ValueError(f"batch size must be an int in 1..{MAX_BATCH}, got {n!r}")
    return n


@dataclass
class ProjectedBatch:
    """One projected batch. Arrays are physical Arrow-typed values; `*_valid` are boolean masks
    (False == null). `rowaddr` is the Lance row address (fragment_id << 32 | offset)."""
    cik: np.ndarray
    fiscal_year: np.ndarray
    rowaddr: np.ndarray | None = None
    cik_valid: np.ndarray | None = None
    fy_valid: np.ndarray | None = None
    cik_type: str = "int64"
    fy_type: str = "int32"


@dataclass
class Accumulator:
    rows: int = 0
    pairs: Counter = field(default_factory=Counter)          # (cik, fy) -> rows, VALID pairs only
    anomalies: Counter = field(default_factory=Counter)
    fragment_rows: dict = field(default_factory=dict)
    year_rows: Counter = field(default_factory=Counter)
    _last: tuple | None = None          # (fragment, offset) of the previously accepted row

    def add(self, b: ProjectedBatch) -> None:
        """Validates and folds one batch. Raises ScanAbort on a type or addressing violation (those make
        the scan untrustworthy, unlike value anomalies, which are only counted). Row addresses must run
        (fragment, 0), (fragment, 1), ... with strictly increasing fragments: any skipped, duplicated or
        out-of-order row aborts."""
        if b.cik_type != "int64" or b.fy_type != "int32":
            raise ScanAbort(f"unexpected physical types cik={b.cik_type} fiscal_year={b.fy_type}")
        n = len(b.cik)
        if len(b.fiscal_year) != n:
            raise ScanAbort("cik/fiscal_year length mismatch within a batch")
        if b.rowaddr is None:
            raise ScanAbort("row addresses are required for completeness accounting")
        if len(b.rowaddr) != n:
            raise ScanAbort("rowaddr length mismatch")
        if n:
            addr = np.asarray(b.rowaddr, dtype=np.int64)
            frag, off = addr >> 32, addr & 0xFFFFFFFF
            if self._last is None:
                if off[0] != 0:
                    raise ScanAbort("first row of the scan is not at offset 0")
            else:
                lf, lo = self._last
                same0 = frag[0] == lf
                if not ((same0 and off[0] == lo + 1) or (frag[0] > lf and off[0] == 0)):
                    raise ScanAbort("row address discontinuity at a batch boundary (skipped/duplicated rows)")
            if n > 1:
                same = frag[1:] == frag[:-1]
                ok = (same & (off[1:] == off[:-1] + 1)) | (~same & (frag[1:] > frag[:-1]) & (off[1:] == 0))
                if not ok.all():
                    raise ScanAbort("row address discontinuity inside a batch (skipped/duplicated rows)")
            self._last = (int(frag[-1]), int(off[-1]))
            uf, cf = np.unique(frag, return_counts=True)
            for f, k in zip(uf.tolist(), cf.tolist()):
                self.fragment_rows[f] = self.fragment_rows.get(f, 0) + k
        cv = np.ones(n, bool) if b.cik_valid is None else b.cik_valid
        fv = np.ones(n, bool) if b.fy_valid is None else b.fy_valid
        cik = np.asarray(b.cik, dtype=np.int64)
        fy = np.asarray(b.fiscal_year, dtype=np.int64)
        self.anomalies["null_cik"] += int((~cv).sum())
        self.anomalies["null_fiscal_year"] += int((~fv).sum())
        both = cv & fv
        bad_cik = both & ((cik <= 0) | (cik > MAX_CIK))
        bad_fy = both & ((fy < FY_WINDOW[0]) | (fy > FY_WINDOW[1]))
        self.anomalies["nonpositive_or_oversized_cik"] += int(bad_cik.sum())
        self.anomalies["fiscal_year_outside_contract_window"] += int((bad_fy & ~bad_cik).sum())
        good = both & ~bad_cik & ~bad_fy
        self.anomalies["rows_excluded_from_inventory"] += int(n - good.sum())
        if good.any():
            keys = np.stack([cik[good], fy[good]], axis=1)
            uniq, counts = np.unique(keys, axis=0, return_counts=True)
            for (c, y), k in zip(uniq.tolist(), counts.tolist()):
                self.pairs[(c, y)] += k
            if len(self.pairs) > MAX_PAIRS:
                raise ScanAbort(f"distinct pair cardinality exceeded {MAX_PAIRS}")
        self.rows += n

    def finalize_years(self):
        self.year_rows = Counter()
        for (_c, y), k in self.pairs.items():
            self.year_rows[y] += k


def read_rss() -> int:
    import psutil
    return psutil.Process().memory_info().rss


@dataclass
class Guard:
    baseline_rss: int
    started: float
    rss_fn: object = read_rss
    clock: object = time.monotonic
    time_limit_s: float = TIME_LIMIT_S
    inc_limit: int = RSS_INCREMENT_LIMIT
    abs_limit: int = RSS_ABSOLUTE_LIMIT

    def check(self):
        rss = self.rss_fn()
        if rss - self.baseline_rss > self.inc_limit:
            raise ScanAbort(f"RSS increment ceiling exceeded ({rss - self.baseline_rss} bytes)")
        if rss > self.abs_limit:
            raise ScanAbort(f"absolute RSS ceiling exceeded ({rss} bytes)")
        if self.clock() - self.started > self.time_limit_s:
            raise ScanAbort("scan time ceiling exceeded")
        return rss


@dataclass
class ScanResult:
    complete: bool
    reason: str | None
    acc: Accumulator
    table_version_before: object
    table_version_after: object
    count_before: int
    count_after: int
    fingerprint_before: str
    fingerprint_after: str
    fragments_expected: int
    fragments_scanned: int
    peak_rss_increment: int
    elapsed_s: float
    progress: list


def scan_inventory(source, *, guard: Guard, expected_rows: int, batch_size: int = MAX_BATCH, log=lambda _m: None) -> ScanResult:
    """Sequential, single-worker scan. `complete` is True only if every completeness gate holds:
    stable version + fingerprint, every fragment scanned with contiguous addresses, and
    sum(rows) == count_before == count_after == expected_rows. Never raises on ScanAbort / Ctrl-C:
    returns complete=False with a reason."""
    check_batch_size(batch_size)
    acc = Accumulator()
    v0, c0, f0 = source.version(), source.row_count(), source.fingerprint()
    n_frag = source.num_fragments()
    peak, progress, last_log, reason = 0, [], 0, None
    try:
        # 1) small probe batch (<= FIRST_BATCH rows) while RSS/latency are observed; validated, never aggregated
        probe = source.probe(FIRST_BATCH)
        if len(probe.cik) > FIRST_BATCH:
            raise ScanAbort("probe batch larger than the first-batch limit")
        peak = max(peak, guard.check() - guard.baseline_rss)
        # 2) ONE sequential single-worker pass; a batch is validated, folded, then released
        for batch in source.scan(batch_size):
            if len(batch.cik) > batch_size:
                raise ScanAbort("batch larger than the requested batch size")
            acc.add(batch)
            peak = max(peak, guard.check() - guard.baseline_rss)
            if acc.rows - last_log >= PROGRESS_EVERY:
                last_log = acc.rows
                progress.append({"rows": acc.rows, "elapsed_s": round(guard.clock() - guard.started, 2),
                                 "rss_increment": peak, "distinct_pairs": len(acc.pairs)})
                log(f"rows={acc.rows:,} pairs={len(acc.pairs):,} rss+={peak/2**20:.0f}MiB")
    except ScanAbort as exc:
        reason = exc.reason
    except KeyboardInterrupt:
        reason = "interrupted"
    v1, c1, f1 = source.version(), source.row_count(), source.fingerprint()
    acc.finalize_years()
    problems = []
    if reason:
        problems.append(reason)
    if v0 != v1:
        problems.append(f"table version changed {v0}->{v1}")
    if f0 != f1:
        problems.append("table file fingerprint changed during scan")
    if not (c0 == c1 == expected_rows):
        problems.append(f"row count mismatch before={c0} after={c1} expected={expected_rows}")
    if acc.rows != expected_rows:
        problems.append(f"scanned rows {acc.rows} != expected {expected_rows}")
    if acc.rows == 0:
        problems.append("empty index: nothing observed, so no absence can be asserted")
    if len(acc.fragment_rows) != n_frag:
        problems.append(f"fragments observed {len(acc.fragment_rows)} != fragments in table stats {n_frag}")
    complete = not problems
    return ScanResult(complete, "; ".join(problems) or None, acc, v0, v1, c0, c1, f0, f1, n_frag,
                      len(acc.fragment_rows), peak, round(guard.clock() - guard.started, 3), progress)


# ------------------------------------------------------------------ coverage derivation
def pair_state(result: ScanResult, cik: int, fy: int) -> str:
    """(CIK, FY) coverage: present if observed; absent only from a verified-complete enumeration; else unverified."""
    if (int(cik), int(fy)) in result.acc.pairs:
        return "present"
    return "absent" if result.complete else "unverified"


def cik_state(result: ScanResult, cik: int) -> str:
    if any(c == int(cik) for (c, _y) in result.acc.pairs):
        return "present"
    return "absent" if result.complete else "unverified"


def cik_year_map(result: ScanResult) -> dict:
    m: dict = {}
    for (c, y), k in result.acc.pairs.items():
        m.setdefault(c, {})[y] = k
    return m


def compare_with_xbrl(result: ScanResult, xbrl_ciks) -> dict:
    """Aggregate dense vs XBRL CIK comparison. Dense-only CIKs are counted, never named.
    Counts of `xbrl_only` are only an absence claim when the enumeration is complete."""
    dense = set(cik_year_map(result))
    x = {int(c) for c in xbrl_ciks}
    out = {"dense_distinct_ciks": len(dense), "xbrl_distinct_ciks": len(x), "intersection": len(dense & x),
           "dense_only_unidentified": len(dense - x),
           "xbrl_only": len(x - dense) if result.complete else None,
           "xbrl_only_state": "absent_from_complete_inventory" if result.complete else "unverified"}
    return out


def inventory_doc(result: ScanResult, header: dict) -> dict:
    rows = [[c, y, k] for (c, y), k in sorted(result.acc.pairs.items())]
    body = json.dumps(rows, separators=(",", ":")).encode("utf-8")
    return {"format": "group3-dense-coverage-inventory", "version": 1, "complete": result.complete,
            **header, "pairs_sha256": hashlib.sha256(body).hexdigest(), "pairs": rows}


def sha256_file(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json_atomic(path, doc, *, allow_replace_complete: bool = False) -> Path:
    """Atomic temp+replace. A partial document (`complete` not True) is only ever written to
    `<name>.partial.json`, so it cannot overwrite a complete one. A complete document replacing a
    different existing complete one needs `allow_replace_complete` (explicit versioning)."""
    path = Path(path)
    target = path
    if doc.get("complete") is not True:
        target = path.with_name(path.stem + ".partial.json")   # a partial result never takes the canonical name
    elif path.exists():
        try:
            existing = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            existing = {}
        if existing.get("complete") is True and not allow_replace_complete and existing != doc:
            raise FileExistsError(f"{path.name} already holds a complete inventory; use explicit versioning")
    tmp = target.with_name(target.name + ".tmp")
    tmp.write_text(json.dumps(doc, indent=1, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, target)
    return target


__all__ = [
    "ALLOWED_COLUMNS", "FY_WINDOW", "MAX_BATCH", "FIRST_BATCH", "ProjectionError", "ScanAbort", "ProjectedBatch",
    "Accumulator", "Guard", "ScanResult", "check_projection", "check_batch_size", "scan_inventory", "pair_state",
    "cik_state", "cik_year_map", "compare_with_xbrl", "inventory_doc", "sha256_file", "write_json_atomic", "read_rss",
]
