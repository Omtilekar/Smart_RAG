"""FinanceBench PDF retrieval-component benchmark: scoped oracle filing, offline, no generation."""
from __future__ import annotations

import collections
import hashlib
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
DATA = ROOT / 'data/financebench/financebench_merged.jsonl'
BENCH = ROOT / 'artifacts/benchmark/financebench/a82c1b8ce54ea4fd343da5cac484e1d19f8cad9b8702b966cd8e11924ff25391'
GOLD = BENCH / 'per_question_results.json'
OUTPUT = ROOT / 'reports/financebench_pdf_components_2026_12_01.json'
SOURCE_SHA = '7a1c81789e0fd2f1c37057a7ec0097756d726b05e7228e68e57db8e18c54fd0b'
GOLD_SHA = 'b5faa78958d688a0457c26c4035e0052aa22e3aba3cf7e331b0cce392fea2224'


def metrics(ranked_ids, gold_ids):
    gold = set(gold_ids)
    if not gold:
        return None
    hits = [i for i, c in enumerate(ranked_ids[:10], 1) if c in gold]
    return {'gold_chunks': len(gold), 'recall_at_5': len(set(ranked_ids[:5]) & gold) / len(gold),
            'recall_at_10': len(set(ranked_ids[:10]) & gold) / len(gold),
            'hit_at_10': bool(hits), 'mrr_at_10': 1.0 / min(hits) if hits else 0.0}


def aggregate(results):
    scored = [r['metrics'] for r in results if r['metrics'] is not None]
    if not scored:
        return {'n': 0}
    return {'n': len(scored), **{k: sum(float(r[k]) for r in scored)/len(scored)
            for k in ('recall_at_5', 'recall_at_10', 'hit_at_10', 'mrr_at_10')}}


def candidate_indices(scores, k=10):
    """All passages whose lexical score can reach top k, including boundary ties."""
    if not scores:
        return []
    threshold = sorted(scores, reverse=True)[min(k, len(scores)) - 1]
    return [i for i, score in enumerate(scores) if score >= threshold]


def read_verified(path, sha):
    content = path.read_bytes()
    if hashlib.sha256(content).hexdigest() != sha:
        raise ValueError(f'input identity mismatch: {path.name}')
    return content


def main():
    if OUTPUT.exists():
        raise SystemExit('Refusing to overwrite previous result')
    for k in ('HF_HUB_OFFLINE', 'TRANSFORMERS_OFFLINE', 'HF_HUB_DISABLE_TELEMETRY', 'DO_NOT_TRACK'):
        os.environ[k] = '1'
    rows = [json.loads(x) for x in read_verified(DATA, SOURCE_SHA).splitlines() if x.strip()]
    gold = json.loads(read_verified(GOLD, GOLD_SHA))
    gold_by_id = {x['financebench_id']: x for x in gold}
    if len(rows) != 150 or len(gold_by_id) != 150 or {r['financebench_id'] for r in rows} != set(gold_by_id):
        raise ValueError('benchmark population mismatch')
    from src.eval.local_runtime_boundary import install_boundary, allow_existing_lancedb_noop
    from src.eval.local_session_5_1w import protected_roots, protected_test_path, store_inventory
    from src.index.lancedb_index_full import open_chunk_table_read_only
    from src.embeddings.model_registry import QWEN3_EMBEDDING, load_model, encode_queries, encode_passages
    from src.retrieval.lexical import bm25_scores
    from src.retrieval.query_scope import company_name_variants, scope_cleaned_query
    from src.config import get_settings, resolve_device
    import numpy as np
    import lancedb
    before = store_inventory()
    install_boundary(protected_roots=protected_roots(ROOT), protected_test=protected_test_path())
    index = BENCH / 'index'
    with allow_existing_lancedb_noop(index, approved_root=index, approved_callers=(main.__code__,)):
        db = lancedb.connect(str(index))
        table = open_chunk_table_read_only(db)
        if table.count_rows() != 22423:
            raise ValueError('unexpected FinanceBench PDF index size')
        table_version = table.version
        chunk_rows = table.search().select(['chunk_id', 'doc_name', 'text']).limit(22424).to_arrow().to_pylist()
    if len(chunk_rows) != 22423 or len({x['chunk_id'] for x in chunk_rows}) != 22423:
        raise ValueError('PDF chunks missing or duplicated')
    by_doc = collections.defaultdict(list)
    for chunk in chunk_rows:
        by_doc[chunk['doc_name']].append(chunk)
    for row in rows:
        g = gold_by_id[row['financebench_id']]
        ids = {c['chunk_id'] for c in by_doc[row['doc_name']]}
        if g['doc_name'] != row['doc_name'] or not set(g['gold_chunk_ids']) <= ids:
            raise ValueError('gold labels do not match PDF chunk corpus')
    model = load_model(QWEN3_EMBEDDING, device=resolve_device(get_settings().device))
    qs = [scope_cleaned_query(r['question'], company_name_keys=company_name_variants([r['company']]),
                              cik_filtered=True, fiscal_year_filtered=True) for r in rows]
    qvecs = encode_queries(QWEN3_EMBEDDING, model, qs, batch_size=8)
    by_question_doc = collections.defaultdict(list)
    for i, row in enumerate(rows):
        by_question_doc[row['doc_name']].append(i)
    results = []
    start = time.monotonic()
    for n, (doc, indices) in enumerate(sorted(by_question_doc.items()), 1):
        if time.monotonic() - start > 1800:
            raise TimeoutError('30 minute bounded run reached')
        chunks = by_doc[doc]
        lexical = {i: bm25_scores(qs[i], [c['text'] for c in chunks]) for i in indices}
        candidates = {i: candidate_indices(lexical[i]) for i in indices}
        union = sorted({j for group in candidates.values() for j in group})
        vectors = encode_passages(QWEN3_EMBEDDING, model, [chunks[j]['text'] for j in union], batch_size=8)
        vector_positions = {chunk_index: pos for pos, chunk_index in enumerate(union)}
        for i in indices:
            similarities = vectors @ qvecs[i]
            order = sorted(candidates[i], key=lambda j: (-lexical[i][j], -float(similarities[vector_positions[j]]), j))[:10]
            retrieved = [chunks[j]['chunk_id'] for j in order]
            g = gold_by_id[rows[i]['financebench_id']]
            all_aligned = bool(g['alignment_statuses']) and all(s in ('exact','normalized_exact') for s in g['alignment_statuses'])
            results.append({'financebench_id': rows[i]['financebench_id'], 'doc_name': doc,
                'question_type': rows[i]['question_type'], 'doc_type': rows[i]['doc_type'],
                'alignment_statuses': g['alignment_statuses'], 'all_evidence_aligned': all_aligned,
                'gold_chunk_ids': g['gold_chunk_ids'], 'retrieved_chunk_ids': retrieved,
                'metrics': metrics(retrieved, g['gold_chunk_ids'])})
        if n % 10 == 0 or n == len(by_question_doc):
            print(f'Completed {n}/{len(by_question_doc)} filings; {len(results)}/150 questions', flush=True)
    after = store_inventory()
    results.sort(key=lambda x:x['financebench_id'])
    summary = {'source_sha256': SOURCE_SHA, 'gold_sha256': GOLD_SHA, 'historical_pdf_table_version': table_version,
        'corpus_documents': len(by_doc), 'corpus_chunks': len(chunk_rows), 'questions': len(results),
        'label': 'EXPOSED FINANCEBENCH; GOLD-FILING-ORACLE COMPONENT BENCHMARK',
        'model': QWEN3_EMBEDDING.repository, 'model_revision': QWEN3_EMBEDDING.revision,
        'ranker': 'production scope-cleaned BM25; Qwen3 dense ordering breaks lexical ties',
        'optimization': 'only lexical top-10 score groups (including boundary ties) encoded; no gold used',
        'primary_all_evidence_aligned': aggregate([x for x in results if x['all_evidence_aligned']]),
        'secondary_any_evidence_aligned': aggregate(results),
        'unscorable_no_aligned_evidence': sum(x['metrics'] is None for x in results),
        'store_inventory_unchanged': before == after, 'provider_calls': 0, 'protected_test_opened': False,
        'elapsed_seconds': time.monotonic()-start, 'results': results,
        'limitations': ['oracle supplied gold filing; not filing retrieval, routing or end-to-end',
          'historical PDF corpus and benchmark exposed during development; not independent',
          'gold chunk mappings sometimes mark an entire page when evidence spans chunks; can over-credit',
          'PDF benchmark uses BGE-tokenized page chunks and contains forms outside the 10-K production corpus',
          'Qwen3 model used as embedding encoder only; no generation or judge',
          'store comparison checks paths, sizes and mtimes, not full content hashes']}
    OUTPUT.parent.mkdir(exist_ok=True)
    with OUTPUT.open('x', encoding='utf-8') as f:
        json.dump(summary, f, indent=2); f.write('\n')
    print(json.dumps({k: summary[k] for k in ('questions','primary_all_evidence_aligned','secondary_any_evidence_aligned','unscorable_no_aligned_evidence','store_inventory_unchanged','elapsed_seconds')}))


if __name__ == '__main__':
    main()
