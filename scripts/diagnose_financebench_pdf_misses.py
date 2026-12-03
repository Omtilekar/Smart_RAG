"""Exposed FinanceBench PDF-component diagnostics; oracle filing; offline, no generation."""
from __future__ import annotations
import collections
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.evaluate_financebench_pdf_components import DATA, BENCH, GOLD, SOURCE_SHA, GOLD_SHA, read_verified, metrics, aggregate, candidate_indices
BASELINE=ROOT/'reports/financebench_pdf_components_2026_12_01.json'
OUT=ROOT/'reports/financebench_pdf_diagnosis_2026_12_01'


def evidence_characterization(row, pages, chunks):
    from src.eval.financebench import align_evidence_item, normalize_whitespace
    from scripts.run_financebench_validation import page_node_from_json
    page_map={p['page_number']:page_node_from_json(p) for p in pages['pages']}
    items=[]
    for ev in row['evidence']:
        alignment=align_evidence_item(ev['evidence_page_num'],ev['evidence_text'],page_map)
        text=normalize_whitespace(ev['evidence_text'])
        matching=[c['chunk_id'] for c in chunks if c['page_number']==alignment.page_number and text and text in normalize_whitespace(c['text'])]
        items.append({'alignment':alignment.status,'page_number':alignment.page_number,
                      'mapping':'exact_whole_excerpt_in_chunk' if matching else 'page_fallback' if alignment.page_number is not None else 'unmatched',
                      'whole_excerpt_chunks':len(matching)})
    return items


def main():
    if OUT.exists(): raise SystemExit('output exists; refusing overwrite')
    for k in ('HF_HUB_OFFLINE','TRANSFORMERS_OFFLINE','HF_HUB_DISABLE_TELEMETRY','DO_NOT_TRACK'): os.environ[k]='1'
    rows={r['financebench_id']:r for r in (json.loads(x) for x in read_verified(DATA,SOURCE_SHA).splitlines() if x.strip())}
    gold={r['financebench_id']:r for r in json.loads(read_verified(GOLD,GOLD_SHA))}
    base_bytes=BASELINE.read_bytes(); base=json.loads(base_bytes)
    eligible=[r for r in base['results'] if r['all_evidence_aligned']]
    if len(eligible)!=68 or sum(not r['metrics']['hit_at_10'] for r in eligible)!=38:
        raise ValueError('unexpected baseline population')
    from src.eval.local_runtime_boundary import install_boundary,allow_existing_lancedb_noop
    from src.eval.local_session_5_1w import protected_roots,protected_test_path,store_inventory
    from src.index.lancedb_index_full import open_chunk_table_read_only
    from src.embeddings.model_registry import QWEN3_EMBEDDING,load_model,encode_queries,encode_passages
    from src.embeddings.bge import load_model as load_bge, encode_queries as encode_bge_queries
    from src.rerank.cross_encoder import CROSS_ENCODER_MINILM_L6,load_model as load_reranker,score_pairs,validate_scores
    from src.retrieval.lexical import bm25_scores,rank_order
    from src.retrieval.query_scope import company_name_variants,scope_cleaned_query
    from src.config import get_settings,resolve_device
    import numpy as np
    import lancedb
    before=store_inventory()
    install_boundary(protected_roots=protected_roots(ROOT),protected_test=protected_test_path())
    index=BENCH/'index'
    with allow_existing_lancedb_noop(index,approved_root=index,approved_callers=(main.__code__,)):
        table=open_chunk_table_read_only(lancedb.connect(str(index)))
        if table.count_rows()!=22423:raise ValueError('PDF index size mismatch')
        all_chunks=table.search().select(['chunk_id','doc_name','page_number','text','vector']).limit(22424).to_arrow().to_pylist()
    if len(all_chunks)!=22423 or len({c['chunk_id'] for c in all_chunks})!=22423:raise ValueError('PDF index identity mismatch')
    bydoc=collections.defaultdict(list)
    for c in all_chunks:bydoc[c['doc_name']].append(c)
    device=resolve_device(get_settings().device)
    encoder=load_model(QWEN3_EMBEDDING,device=device)
    reranker=load_reranker(CROSS_ENCODER_MINILM_L6,device=device)
    bge=load_bge(device=device)
    qs=[]
    for b in eligible:
        r=rows[b['financebench_id']]
        qs.append(scope_cleaned_query(r['question'],company_name_keys=company_name_variants([r['company']]),cik_filtered=True,fiscal_year_filtered=True))
    qvecs=encode_queries(QWEN3_EMBEDDING,encoder,qs,batch_size=8)
    bge_qvecs=encode_bge_queries(bge,qs,batch_size=32)
    by_questions=collections.defaultdict(list)
    for i,b in enumerate(eligible):by_questions[b['doc_name']].append(i)
    results=[]; start=time.monotonic()
    for count,(doc,indices) in enumerate(sorted(by_questions.items()),1):
        if time.monotonic()-start > 2400:raise TimeoutError('run exceeded 40 minute bound')
        chunks=bydoc[doc]
        lexical={i:bm25_scores(qs[i],[x['text'] for x in chunks]) for i in indices}
        candidates={i:candidate_indices(lexical[i],50) for i in indices}
        union=sorted({j for group in candidates.values() for j in group})
        vectors=encode_passages(QWEN3_EMBEDDING,encoder,[chunks[j]['text'] for j in union],batch_size=8)
        vector_positions={j:pos for pos,j in enumerate(union)}
        bge_vectors=np.asarray([c['vector'] for c in chunks],dtype=np.float32)
        pages=json.loads((BENCH/'parsed'/f'{doc}.json').read_text(encoding='utf-8'))
        for i in indices:
            b=eligible[i]; ident=b['financebench_id']; row=rows[ident]; g=gold[ident]
            similarities=vectors@qvecs[i]
            bge_sim=bge_vectors@bge_qvecs[i]
            dense=sorted(range(len(chunks)),key=lambda j:(-float(bge_sim[j]),j))
            bm=sorted(candidates[i],key=lambda j:(-lexical[i][j],-float(similarities[vector_positions[j]]),j))
            strategies={'bge_dense':dense[:10],'bm25':bm[:10]}
            for name,pool in (('rerank_bm25_top50',bm[:50]),('rerank_bge_dense_top50',dense[:50])):
                logits=score_pairs(reranker,qs[i],[chunks[j]['text'] for j in pool],batch_size=16)
                validate_scores(logits,expected_count=len(pool))
                strategies[name]=[pool[j] for j in np.argsort(-logits,kind='stable')[:10]]
            ranked={k:[chunks[j]['chunk_id'] for j in v] for k,v in strategies.items()}
            gold_ids=set(g['gold_chunk_ids'])
            first_bm_rank=next((rank for rank,j in enumerate(bm,1) if chunks[j]['chunk_id'] in gold_ids),None)
            first_dense_rank=next((rank for rank,j in enumerate(dense,1) if chunks[j]['chunk_id'] in gold_ids),None)
            characterization=evidence_characterization(row,pages,chunks)
            hint=bool(re.search(r'\b(?:table|balance sheet|income statement|cash flows?|financial statements?|statement of|annual report)\b',row['question'],re.I))
            results.append({'id':ident,'doc_name':doc,'doc_type':row['doc_type'],'question_type':row['question_type'],
                'baseline_hit':b['metrics']['hit_at_10'],'baseline_top10_reproduced':ranked['bm25']==b['retrieved_chunk_ids'],
                'evidence':characterization,'table_or_statement_wording_heuristic':hint,
                'gold_first_bm25_rank_censored_at_50':first_bm_rank,'gold_first_bge_dense_rank':first_dense_rank,
                'metrics':{k:metrics(v,gold_ids) for k,v in ranked.items()},'ranked_chunk_ids':ranked})
        print(f'Completed {count}/{len(by_questions)} filings; {len(results)}/68 questions',flush=True)
    after=store_inventory()
    results.sort(key=lambda x:x['id'])
    summary={'label':'EXPOSED FINANCEBENCH; GOLD-FILING-ORACLE COMPONENT DIAGNOSTIC',
        'questions':len(results),'original_baseline_sha256':hashlib.sha256(base_bytes).hexdigest(),
        'bm25_top10_exact_reproductions':sum(r['baseline_top10_reproduced'] for r in results),
        'arms':{name:aggregate([{'metrics':r['metrics'][name]} for r in results]) for name in ('bm25','bge_dense','rerank_bm25_top50','rerank_bge_dense_top50')},
        'baseline_misses':[r['id'] for r in results if not r['baseline_hit']],
        'store_inventory_unchanged':before==after,'provider_calls':0,'protected_test_opened':False,
        'bm25_tiebreak_embedding_model':QWEN3_EMBEDDING.repository,'dense_embedding_model':'BAAI/bge-small-en-v1.5',
        'reranker_model':CROSS_ENCODER_MINILM_L6.repository,
        'elapsed_seconds':time.monotonic()-start,'results':results,
        'limitations':['historical evidence page fallback can over-credit matches','gold filing supplied',
          'model-authored analysis, exposed benchmark, no independent human adjudication','dense uses historical BGE vectors, not the current Qwen production index','no end-to-end answer scoring',
          'first rank of any labeled chunk does not show full evidence coverage','store inventory is metadata only']}
    OUT.mkdir(parents=True)
    with (OUT/'results.json').open('x',encoding='utf-8') as f:json.dump(summary,f,indent=2);f.write('\n')
    print(json.dumps({k:summary[k] for k in ('questions','bm25_top10_exact_reproductions','arms','store_inventory_unchanged','elapsed_seconds')}))

if __name__=='__main__':main()
