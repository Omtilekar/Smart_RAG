# Group 3 Task 4.B5 — Safe company alias resolution (offline)

Offline only. Not wired to `/query`; `ScopePolicy`, `understanding.py`, `rules.py`, `concepts.py` (B4, not live), the
retriever, cache and guards are untouched (static test: no live module imports `src.router.aliases`).
Code: `src/router/aliases.py`. Registry: `configs/group3_company_aliases.json` (seeds `…_alias_seeds.json`, probes
`…_alias_probes.json`). Scripts: `scripts/build_group3_company_aliases.py`, `scripts/evaluate_group3_company_aliases.py`.
Results: `results/group3_company_aliases.json` (aggregates only). Tests: `tests/test_company_aliases.py` (65).

## Verdict: CONDITIONAL GO (limited curated aliases) for a separate B6 review

All safety gates passed, but coverage is 31 developer-reviewed aliases, the probes are developer-authored, and one
integration hazard (below) must be solved in B6.

## Evidence sources (local only)

`data/xbrl.duckdb` → `submissions(adsh, cik BIGINT, name, form, fiscal_year, fp, period, filed)`: 218,166 rows, **10,757 CIKs,
13,484 distinct (cik, name) pairs**, 13,230 distinct normalized names. This is the XBRL population, **not** the full
1993–2020 dense corpus; no claim of index coverage is made. 53 normalized names map to more than one CIK (e.g. `WALT DISNEY CO`
→ two CIKs). No tickers, brands, former names or effective dates exist locally, so tickers (MSFT), product brands
(Google, YouTube, Facebook) and acronyms (IBM) are **pending**, not guessed. No external data was used.

Finding for B6: `build_production_gazetteer` builds `{name: cik}`, so for the 41 exact name strings shared by several CIKs the
live gazetteer silently keeps one arbitrary CIK (the B1 extractor resolves 41/41 of them to a single CIK). The alias resolver
reports all 53 normalized collisions as `ambiguous`.

## Alias contract

Registry (`format group3-company-aliases`, `version 1`, SHA-256 checksum over the `approved` list, source fingerprint = hash of
all 13,484 (cik, name) pairs): per approved alias — literal alias, normalized key, integer CIK, observed canonical registrant name,
`alias_type` ∈ {`verified_short_name`, `legal_name_variant`}, provenance (`source_kind`, artifact, table, lookup keys, all observed names
for the CIK, XBRL fiscal-year range, a statement that it is CIK-scoped with no effective dates), review block (reviewer, rationale,
non-confusability statement). `pending` and `rejected` lists are kept for audit and are never loaded. Reviewer = this developer
session; **not independent human adjudication**.

Normalization (only): NFKC, casefold, every run of non-alphanumerics → one space. No suffix stripping, stemming, fuzzy or semantic matching.

Automatic gates (re-run by the builder and again at resolver construction, fail-closed with `AliasRegistryError`):
canonical name exists for that CIK and maps to exactly one CIK; alias key ≥ 4 chars and not numeric; alias key is **not any official name**;
alias is **not a whole-token sequence inside the name of a different CIK**; keys unique across the registry.

Result of the 58 reviewed seeds: **31 approved (30 CIKs)**, **16 pending** (tickers, acronym, product brands, common words — Visa, Target,
Gap, Oracle, Amazon — and Tesla/Chevron/Nike/Adobe, which are also ordinary nouns/names), **11 rejected by gate**: Apple (Apple Hospitality REIT, Apple REIT Ten…),
Intel (Arias Intel Corp), Meta (Meta Financial Group…), Caterpillar (Caterpillar Financial Services), General Electric (Portland General Electric),
General Motors (… Financial), Ford Motor (… Credit), Alphabet (Alphabet Holding Co), Coca Cola (bottlers), Wells Fargo (… Real Estate Investment), Disney (`WALT DISNEY CO` → 2 CIKs).
Diagnostic only: blind legal-suffix stripping would create 11,892 candidates, of which 36 collide with each other, 15 equal another official name,
414 sit inside another CIK's name and 130 are too short — and the ~11.3k that pass the mechanical gates still include common words and brands,
so mechanical passing is necessary but not sufficient.

## Resolver behaviour (`CompanyAliasResolver.resolve_mentions`)

| status | meaning | `ciks` | `safe_cik` |
|---|---|---|---|
| `none` | no official name/approved alias/known CIK number | () | None |
| `resolved` | exactly one CIK (several spellings of one company agree) | (cik,) | cik |
| `multiple` | ≥2 distinct, individually unambiguous CIKs, in order of appearance | all | None |
| `ambiguous` | a name shared by several CIKs, partial overlap, unknown/malformed CIK number, truncated input | () + `candidates` | None |
| `conflicting` | a numeric CIK set differs from the name-resolved set | () + `candidates` | None |

Whole-token n-gram lookup, longest span first; ties and partial overlaps are reported, never broken by order; results are invariant to
registry/gazetteer ordering (tested over all permutations). Numeric CIK mentions are validated against the official CIK set. Injection text
has no authority (the only inputs are names and CIK numbers). `index_membership` is always `"unverified"`: nothing widens or falls back.
Initialization performs no I/O (callers pass `(name, cik)` pairs and a registry dict).

## Evaluation (`results/group3_company_aliases.json`)

- **Official names**: 13,177 unique normalized names, **0 remapped or missed, 0 changes vs the exact-only resolver**; the B1 extractor also resolves all of them;
  the 53 shared names are all `ambiguous` (B1's production-style gazetteer silently picks one CIK for 41).
- **Probes** (49, developer-authored, frozen before the run, CIKs verified in local data): **49/49**; false-positive CIK assignments **0**; 26 negative probes
  (collisions, tickers, common words, token boundaries, pending aliases, injection, FY-only/no company). Alias probes: B1 baseline 0/5, alias-aware 5/5.
  Registry-derived positives (93 generated forms) 93/93 — mechanics only, not coverage.
- **DEV questions** (development-exposed, 1,932): identical to the exact-only resolver on all 1,932, 0 wrong CIK/set for the 1,646 with company labels,
  9 correctly flagged ambiguous name collisions.
- **Latency**: resolver median 0.029 ms, p95 0.039 ms (n=4,844, local CPU); construction + full validation 0.48 s, ~8.6 MB peak (descriptive; not API latency).
- Registry fresh against the local submissions table (fingerprint match).

## Known limitations observed (not counted in precision)

1. **Unrecognised second company**: "Compare Microsoft and Apple" → `resolved` to Microsoft only (Apple deliberately has no alias). B6 must add a
   comparison/second-entity cue guard (e.g. refuse or ask when comparison cues exist with a single recognised company), otherwise Gate B would narrow to one company.
2. Non-company use of an approved alias still resolves ("the Kroger method…"); reviewer judged approved words company-dominant.
3. Bare "Amazon.com" is unknown (official name is `AMAZON COM INC`).
4. Aliases are CIK-scoped without effective dates; renames/mergers that change the CIK are unsupported. Index membership for a (CIK, FY) is not checked.
5. Only 31 aliases; coverage of natural user phrasing is unmeasured.

## B6 review gates

Compose with `QueryUnderstandingExtractor` without letting an alias override an exact name; map `ambiguous`/`conflicting`/`multiple` onto the existing
`scope_company_ambiguous` / `scope_multi_value_unsupported`; add the comparison-cue guard; fix the production gazetteer's multi-CIK name overwrite;
independent (human) adjudication of the alias list and a blind probe set; live-path tests including cache keys (alias → CIK filter already part of the key).

## Rerun

```powershell
.\.venv\Scripts\python.exe scripts/build_group3_company_aliases.py          # dry run (add --write to regenerate)
.\.venv\Scripts\python.exe -m pytest tests/test_company_aliases.py
.\.venv\Scripts\python.exe -u scripts/evaluate_group3_company_aliases.py --run
```
Read-only DuckDB, no network or models; the evaluation aborts nothing silently — a stale registry shows as `fresh_against_local_submissions: false` and fails the gate.
