"""Read-only FinanceBench retrieval feasibility and production-retriever diagnostic.

No generation, answer scoring, protected TEST access, index writes or network calls.
Scope candidates are not accession-verified; unmatched gold is unscorable.
"""
from __future__ import annotations

import collections
import hashlib
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
SOURCE = ROOT / 'data/financebench/financebench_merged.jsonl'
EXPECTED_HASH = '7a1c81789e0fd2f1c37057a7ec0097756d726b05e7228e68e57db8e18c54fd0b'
OUTPUT = ROOT / 'reports/financebench_production_retrieval_2026_12_01'


def normalized(value):
    return re.sub(r'\s+', ' ', value).strip().casefold()


def resolve_cik(row, names, accession_lookup):
    url = row['doc_link']
    match = re.search(r'CIK-(\d{10})', url, re.IGNORECASE)
    if match:
        return int(match.group(1)), 'cik_in_source_link'
    match = re.search(r'\d{10}-\d{2}-\d{6}', url)
    if match:
        ciks = accession_lookup(match.group())
        if len(ciks) == 1:
            return next(iter(ciks)), 'source_accession_in_submissions'
    def company_key(value):
        return re.sub(r'[^a-z0-9]+', ' ', value.casefold()).strip()
    key = company_key(row['company'])
    found = {int(cik) for cik, name in names if len(key) >= 3 and
             (company_key(name) == key or company_key(name).startswith(key + ' '))}
    return (next(iter(found)), 'unique_name_candidate') if len(found) == 1 else (None, 'unresolved_identity')


def classify(row, names, accession_lookup, normalized_root):
    if row['doc_type'] != '10k':
        return {'status': 'unsupported_form', 'form': row['doc_type']}
    year = str(row['doc_period'])
    if not year.isdigit() or not 1993 <= int(year) <= 2020:
        return {'status': 'outside_corpus_year', 'period': year}
    cik, basis = resolve_cik(row, names, accession_lookup)
    if cik is None:
        return {'status': 'identity_unresolved'}
    doc = normalized_root / f'{cik}_{year}.md'
    if not doc.is_file():
        return {'status': 'no_same_label_filing', 'cik': cik, 'year': int(year), 'identity_basis': basis}
    text = normalized(doc.read_text(encoding='utf-8'))
    matches = [bool(normalized(e['evidence_text'])) and normalized(e['evidence_text']) in text
               for e in row['evidence']]
    return {'status': 'candidate_scope_unverified', 'cik': cik, 'year': int(year),
            'identity_basis': basis, 'full_reference_evidence_items': len(matches),
            'full_reference_evidence_aligned': sum(matches),
            'scope_warning': 'same CIK/year label is not verified filing/accession identity'}


def main():
    if OUTPUT.exists():
        raise SystemExit('Output already exists; refusing to overwrite')
    content = SOURCE.read_bytes()
    if hashlib.sha256(content).hexdigest() != EXPECTED_HASH:
        raise SystemExit('FinanceBench source hash mismatch')
    rows = [json.loads(line) for line in content.splitlines() if line.strip()]
    if len(rows) != 150 or len({r['financebench_id'] for r in rows}) != 150:
        raise SystemExit('Unexpected FinanceBench population')
    import duckdb
    from src.eval.local_session_5_1w import open_read_only_session, store_inventory
    from src.retrieval.production import load_production_contract
    from src.retrieval.scoped_lexical import InFilterLexicalRetriever, lazy_registrant_names, RANKING_BM25_CLEAN
    from src.config import get_settings
    contract = load_production_contract(ROOT)
    norm_root = ROOT / 'artifacts/normalized_full' / contract.phase_4_1_config_hash
    con = duckdb.connect(str(ROOT / 'data/xbrl.duckdb'), read_only=True)
    try:
        names = con.execute('select distinct cik, name from submissions where name is not null').fetchall()
        def accession_lookup(adsh):
            return {int(r[0]) for r in con.execute('select distinct cik from submissions where adsh=?', [adsh]).fetchall()}
        classified = [(r, classify(r, names, accession_lookup, norm_root)) for r in rows]
    finally:
        con.close()
    candidates = [(r, c) for r, c in classified if c['status'] == 'candidate_scope_unverified']
    # Full gold excerpts can span multiple chunks; a reliable span mapping is required to score them.
    if any(c['full_reference_evidence_aligned'] for _, c in candidates):
        raise SystemExit('Aligned evidence requires reviewed span-to-chunk scoring before execution')
    if len(candidates) > 20:
        raise SystemExit('Candidate count exceeded diagnostic bound')
    OUTPUT.mkdir(parents=True)
    session = open_read_only_session()
    settings = get_settings()
    retriever = session.retriever
    if settings.filtered_ranking == RANKING_BM25_CLEAN:
        retriever = InFilterLexicalRetriever(retriever, names_for_cik=lazy_registrant_names(lambda: ROOT / 'data/xbrl.duckdb'))
    results = []
    started = time.monotonic()
    for row, info in candidates:
        if time.monotonic() - started > 300:
            break
        item = {'id': row['financebench_id'], 'doc_name': row['doc_name'], **info,
                'score_status': 'UNSCORABLE_REFERENCE_EVIDENCE_NOT_ALIGNED'}
        try:
            t0 = time.monotonic()
            retrieved = retriever.retrieve(row['question'], k=10, cik=info['cik'], fiscal_year=info['year'])
            item.update(latency_s=time.monotonic()-t0, result_count=len(retrieved),
                        returned_documents=sorted({r.document_id for r in retrieved}),
                        returned_chunk_uids=[r.chunk_uid for r in retrieved], error=None,
                        actual_ranking=getattr(retriever, 'last_ranking', settings.filtered_ranking))
        except Exception as exc:
            item.update(error=type(exc).__name__)
        results.append(item)
    after = store_inventory()
    summary = {'benchmark': 'FinanceBench open-source 150', 'source_sha256': EXPECTED_HASH,
               'scope': 'retrieval-only; candidate filing identity unverified; not end-to-end',
               'classification_counts': dict(collections.Counter(c['status'] for _, c in classified)),
               'per_question_classification': [{'id': r['financebench_id'], 'doc_name': r['doc_name'], **c} for r,c in classified],
               'candidate_count': len(candidates), 'executed': len(results),
               'errors': sum(bool(r.get('error')) for r in results), 'scorable_passages': 0,
               'retrieval_metrics': None, 'results': results, 'filtered_ranking': settings.filtered_ranking,
               'production_index_identity': contract.index_identity_hash, 'row_count': session.row_count,
               'production_store_metadata_unchanged': session.inventory_before == after,
               'provider_calls': 0, 'protected_test_opened': False,
               'limitations': ['same-label candidate filings are not accession-verified',
                   'full reference excerpts were not aligned to source bodies; passage metrics unavailable',
                   'FinanceBench has been exposed to project development; no independence claim',
                   'not an end-to-end workbench evaluation',
                   'store inventory compares paths, sizes and mtimes, not file contents']}
    (OUTPUT / 'retrieval_diagnostic.json').write_text(json.dumps(summary, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({k: summary[k] for k in ('classification_counts','candidate_count','executed','errors','scorable_passages','retrieval_metrics','production_store_metadata_unchanged')}))


if __name__ == '__main__':
    main()
