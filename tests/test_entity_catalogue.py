"""Group 3 Task 4.B7u2 - entity catalogue provenance and separate coverage.
Fixture companies/CIKs are SYNTHETIC; no DB, network, model or index is touched."""

from __future__ import annotations

import copy
import itertools
import subprocess
import sys
from pathlib import Path

import pytest

from src.router import aliases as al
from src.router import catalogue as cat

REPO = Path(__file__).resolve().parents[1]
SRC = {"source_kind": "synthetic_fixture", "artifact": "test", "table": "official"}

# (name, cik, fiscal_year)
ROWS = [
    ("ZORBLAX CORP", 1001, 2010), ("ZORBLAX CORP", 1001, 2012),
    ("OLDNAME HOLDINGS INC", 1002, 2008), ("NEWNAME GROUP INC", 1002, 2015),   # rename
    ("TWINCO INC", 1004, 2011), ("TwinCo Inc", 1005, 2011),                      # shared normalized name
    ("APPLE HOSPITALITY REIT INC", 1006, 2012), ("APPLE INC", 1007, 2012),
    ("PINEBERRY HOLDINGS INC", 1008, 2012),
]


def _entry(alias, cik, canonical, kind="verified_short_name"):
    return {"alias": alias, "key": al.normalize_key(alias), "cik": cik, "canonical_name": canonical, "alias_type": kind,
            "provenance": {**SRC, "lookup": {"cik": cik, "name": canonical}},
            "review": {"status": "approved", "reviewer": "dev", "rationale": "fixture", "non_confusability": "fixture"}}


def _legacy(entries):
    return {"format": al.REGISTRY_FORMAT, "version": al.REGISTRY_VERSION, "approved": entries,
            "checksum": al.compute_checksum(entries)}


LEGACY = _legacy([_entry("Zorblax", 1001, "ZORBLAX CORP"), _entry("Pineberry", 1008, "PINEBERRY HOLDINGS INC")])


def make(rows=ROWS, legacy=LEGACY, **kw):
    return cat.build_catalogue(rows, snapshot_date="2026-11-02", source=SRC, legacy_registry_doc=legacy, **kw)


def find(c, key, status=None):
    return [a for a in c.aliases if a.key == key and (status is None or a.status == status)]


# --------------------------------------------------------------- collisions / duplicates
def test_duplicate_normalized_names_keep_all_ciks():
    c = make()
    twin = find(c, "twinco inc")
    assert {a.ciks for a in twin} == {(1004, 1005)}
    assert len(twin) == 2 and all(a.collision_risk == "shared_name" for a in twin)
    s = cat.CatalogueIndex(c).suggest("TWINCO INC")
    assert s.status == "candidates" and s.candidates == (1004, 1005) and "shared_name_multiple_ciks" in s.reasons


def test_historical_rename_is_former_legal_name_with_observed_not_effective_dates():
    c = make()
    old, new = find(c, "oldname holdings inc")[0], find(c, "newname group inc")[0]
    assert old.alias_type == "former_legal_name" and new.alias_type == "official_name"
    assert old.observed_fy_range == (2008, 2008) and old.dates_status == "observed_filing_fy_range"
    assert old.effective_from is None and old.effective_to is None      # effective dates stay explicit-unknown
    assert old.ciks == new.ciks == (1002,)


def test_legacy_alias_contained_in_other_registrant_is_flagged_and_never_user_facing():
    legacy = _legacy([_entry("Apple", 1007, "APPLE INC")])
    c = make(legacy=legacy, independent_reviews={"apple": ["r1", "r2"]})
    a = find(c, "apple")[0]
    assert a.collision_risk == "contained_in_other_registrant" and a.status == "proposed" and not a.user_facing_ok
    assert a.common_word_risk   # ordinary word as well


def test_ordinary_word_mention_is_flagged_even_with_two_reviewers():
    rows = ROWS + [("TARGET CORP", 1009, 2012)]
    legacy = _legacy([_entry("Target", 1009, "TARGET CORP")])
    c = make(rows, legacy, independent_reviews={"target": ["r1", "r2"]})
    a = find(c, "target", "proposed") or find(c, "target", "reviewed")
    assert a[0].common_word_risk and not a[0].user_facing_ok
    assert "common_word_risk" in cat.CatalogueIndex(c).suggest("Target").reasons


# --------------------------------------------------------------- review and provenance
def test_legacy_developer_review_alone_is_not_user_facing():
    c = make()
    z = find(c, "zorblax")[0]
    assert z.status == "proposed" and z.independent_review_count == 0 and not z.user_facing_ok
    assert "not_independently_adjudicated" in cat.CatalogueIndex(c).suggest("Zorblax").reasons


def test_two_independent_reviewers_make_a_clean_alias_user_facing():
    c = make(independent_reviews={"Zorblax": ["alice", "bob"]})
    z = find(c, "zorblax")[0]
    assert z.status == "reviewed" and z.user_facing_ok and z.independent_review_count == 2
    assert z.provenance["legacy_registry_checksum"] == al.compute_checksum(sorted(LEGACY["approved"], key=lambda r: r["key"]))


def test_same_reviewer_twice_does_not_count_as_two():
    c = make(independent_reviews={"zorblax": ["alice", "Alice "]})
    assert find(c, "zorblax")[0].status == "proposed"


def test_every_alias_carries_provenance_and_snapshot_date():
    for a in make().aliases:
        assert a.snapshot_date == "2026-11-02" and a.provenance.get("source_kind")


def test_legacy_alias_for_cik_missing_from_official_rows_fails_closed():
    with pytest.raises(al.AliasRegistryError):
        make(legacy=_legacy([_entry("Ghost", 9999, "GHOST CORP")]))


# --------------------------------------------------------------- quarantine / identity inference
def test_quarantined_seeds_get_no_cik_and_never_become_suggestions():
    seeds = [{"alias": "MSFT", "canonical_name": "MICROSOFT CORP", "alias_type": "present_ticker",
              "reviewer_reason": "ticker; no local evidence", "review": {"status": "pending"}},
             {"alias": "Google", "canonical_name": "ALPHABET INC.", "alias_type": "brand", "reviewer_reason": "brand"}]
    c = make(quarantined_seeds=seeds)
    q = [a for a in c.aliases if a.status == "quarantined"]
    assert {a.key for a in q} == {"msft", "google"} and all(a.ciks == () and not a.user_facing_ok for a in q)
    s = cat.CatalogueIndex(c).suggest("MSFT")
    assert s.status == "none" and s.reasons == ("quarantined_alias_only",) and s.candidates == ()


def test_unknown_type_in_seed_falls_back_to_brand_not_a_trusted_type():
    c = make(quarantined_seeds=[{"alias": "Widgetron", "alias_type": "totally_new"}])
    assert find(c, "widgetron")[0].alias_type == "brand"


def test_unknown_entity_is_unknown_not_absent():
    s = cat.CatalogueIndex(make()).suggest("Totally Legacy Unlisted Co")
    assert s.status == "none" and s.reasons == ("unknown_entity",) and not s.authorizes_execution


def test_explicit_cik_name_conflict():
    idx = cat.CatalogueIndex(make())
    s = idx.suggest("ZORBLAX CORP", stated_cik=1002)
    assert s.status == "conflicting" and "cik_disagrees_with_name" in s.reasons
    ok = idx.suggest("ZORBLAX CORP", stated_cik=1001)
    assert ok.status == "candidates" and not ok.authorizes_execution


def test_date_uncertainty_is_reported():
    assert "effective_dates_unknown" in cat.CatalogueIndex(make()).suggest("ZORBLAX CORP").reasons


# --------------------------------------------------------------- separate coverage
def test_dense_only_entity_is_not_reported_absent_for_lacking_xbrl_submission():
    ciks = [1001, 1002, 3000]                     # 3000: dense-only (never in XBRL)
    cov = cat.build_coverage(ciks, xbrl_submission_ciks=[1001, 1002], xbrl_fact_ciks=[1001], xbrl_complete=True,
                             dense_present=[3000], dense_complete=False)
    c3000 = cov[3000]
    assert c3000.dense == "present" and c3000.xbrl_submissions == "absent" and c3000.xbrl_facts == "absent"
    assert cov[1001].dense == "unverified"        # partial dense list: a miss is never "absent"
    assert cov[1002].xbrl_facts == "absent" and cov[1002].xbrl_submissions == "present"


def test_absence_requires_a_complete_enumeration():
    partial = cat.build_coverage([1, 2], xbrl_submission_ciks=[1], xbrl_complete=False)
    assert partial[2].xbrl_submissions == "unverified"
    full = cat.build_coverage([1, 2], xbrl_submission_ciks=[1], xbrl_complete=True)
    assert full[2].xbrl_submissions == "absent"


def test_default_coverage_is_unverified_everywhere():
    cov = cat.build_coverage([1])[1]
    assert (cov.dense, cov.xbrl_submissions, cov.xbrl_facts) == ("unverified",) * 3


def test_unknown_cik_coverage_is_unverified_not_absent():
    assert cat.CatalogueIndex(make()).coverage(424242).dense == "unverified"


def test_invalid_coverage_state_rejected():
    with pytest.raises(cat.CatalogueError):
        cat.Coverage(dense="missing")


def test_suggestion_carries_unavailable_coverage_as_unverified():
    s = cat.CatalogueIndex(make()).suggest("ZORBLAX CORP")
    assert s.coverage[1001].dense == "unverified"


# --------------------------------------------------------------- invariants
def test_catalogue_is_order_invariant():
    base = make()
    for perm in itertools.islice(itertools.permutations(ROWS), 0, 400, 37):
        assert make(list(perm)).checksum == base.checksum
    legacy2 = copy.deepcopy(LEGACY)
    legacy2["approved"].reverse()
    legacy2["checksum"] = al.compute_checksum(legacy2["approved"])
    assert make(legacy=legacy2).checksum == base.checksum


def test_checksum_changes_with_review_or_coverage():
    base = make().checksum
    assert make(independent_reviews={"zorblax": ["a", "b"]}).checksum != base
    cov = cat.build_coverage({r[1] for r in ROWS}, xbrl_submission_ciks=[1001], xbrl_complete=True)
    assert make(coverage=cov).checksum != base


def test_no_live_module_imports_the_catalogue():
    out = subprocess.run(
        [sys.executable, "-c",
         "import pathlib,re;hits=[str(p) for d in ('src/api','src/generation','src/retrieval') "
         "for p in pathlib.Path(d).rglob('*.py') if re.search(r'router[. ]+catalogue|import catalogue', p.read_text(encoding='utf-8'))];"
         "print(hits)"], cwd=REPO, capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "[]"
