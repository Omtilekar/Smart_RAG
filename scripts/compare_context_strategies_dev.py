"""DEV-only comparison of neighbor expansion and 32-token overlap; no generation."""
from __future__ import annotations
import hashlib,json,os,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.compare_chunk_strategies_dev import DATASET,score_spans
from scripts.build_split_word_probe import OUTPUT as PROBES
from scripts.evaluate_split_word_probe import score_ranked
from scripts.evaluate_financebench_pdf_components import candidate_indices
OUTPUT=ROOT/'reports/context_strategies_dev_2026_12_01.json'


def overlap_chunks(body,tokenizer,document_id):
    from src.chunk.fixed_window import compute_token_windows
    offsets=[(a,b) for a,b in tokenizer(body,add_special_tokens=False,return_offsets_mapping=True,truncation=False)['offset_mapping'] if b>a]
    windows=compute_token_windows(len(offsets),window_size=256,stride=224)
    result=[]
    for start,end in windows:
        c0=offsets[start][0];c1=offsets[end-1][1]
        while c0>0 and body[c0-1].isalnum() and body[c0].isalnum():c0-=1
        while c1<len(body) and body[c1-1].isalnum() and body[c1].isalnum():c1+=1
        result.append({'document_id':document_id,'char_start':c0,'char_end':c1,'text':body[c0:c1]})
    return result


def merge_intervals(intervals):
    merged=[]
    for start,end in sorted(intervals):
        if end<=start:raise ValueError('invalid interval')
        if merged and start<=merged[-1][1]:merged[-1]=(merged[-1][0],max(merged[-1][1],end))
        else:merged.append((start,end))
    return merged


def expand_neighbors(ranked,indexed):
    by_id={x['chunk_uid']:i for i,x in enumerate(indexed)}
    expanded=[];selected=set()
    for r in ranked:
        i=by_id[r.chunk_uid]
        if indexed[i]['document_id']!=r.document_id:raise ValueError('document mismatch')
        indices=[j for j in range(max(0,i-1),min(len(indexed),i+2)) if indexed[j]['document_id']==r.document_id]
        selected.update(indices)
        expanded.append({'document_id':r.document_id,'char_start':min(indexed[j]['char_start'] for j in indices),
                         'char_end':max(indexed[j]['char_end'] for j in indices)})
    return expanded,selected


def cost(ranges,chunk_count):
    lengths=sum(r['char_end']-r['char_start'] for r in ranges)
    merged=merge_intervals([(r['char_start'],r['char_end']) for r in ranges]) if ranges else []
    unique=sum(b-a for a,b in merged)
    return {'returned_chunks':chunk_count,'total_window_chars':lengths,'unique_source_chars':unique,
            'repeated_window_chars':lengths-unique}


def as_range(x):
    return {'document_id':x.document_id,'char_start':x.char_start,'char_end':x.char_end}


def main():
    if OUTPUT.exists():raise SystemExit('result exists; refusing overwrite')
    for k in ('HF_HUB_OFFLINE','TRANSFORMERS_OFFLINE','HF_HUB_DISABLE_TELEMETRY','DO_NOT_TRACK'):os.environ[k]='1'
    source=DATASET.read_bytes();all_rows={x['question_id']:x for x in json.loads(source)['rows']}
    probe_bytes=PROBES.read_bytes();probes=json.loads(probe_bytes)['rows']
    byid={x['source_dev_question_id']:x for x in probes}
    if len(probes)!=12 or len(byid)!=12:raise ValueError('unexpected probes')
    from src.eval.local_session_5_1w import open_read_only_session,store_inventory
    from src.embeddings.model_registry import QWEN3_EMBEDDING,encode_queries,encode_passages
    from src.embeddings.bge import MODEL_REPO,MODEL_REVISION
    from src.chunk.fixed_window import parse_normalized_document
    from src.normalize.edgar_markdown import FULL_CORPUS_FRONTMATTER_KEYS
    from src.retrieval.scoped_lexical import InFilterLexicalRetriever,lazy_registrant_names
    from src.retrieval.query_scope import company_name_variants,scope_cleaned_query
    from src.retrieval.lexical import bm25_scores
    from transformers import AutoTokenizer
    import numpy as np
    session=open_read_only_session();tokenizer=AutoTokenizer.from_pretrained(MODEL_REPO,revision=MODEL_REVISION,local_files_only=True)
    names=lazy_registrant_names(lambda:ROOT/'data/xbrl.duckdb')
    retriever=InFilterLexicalRetriever(session.retriever,names_for_cik=names)
    synthetic=[];actual=[];start=time.monotonic()
    for n in range(1,51):
        if time.monotonic()-start>1800:raise TimeoutError('30 minute run limit exceeded')
        qid=f'cand-B-{n:03}';row=all_rows[qid];cik=row['cik'];fy=row['fiscal_year'];spans=row['gold_evidence_spans'];doc=spans[0]['document_id']
        file=ROOT/'artifacts/normalized_full'/session.contract.phase_4_1_config_hash/(Path(doc).stem+'.md');content=file.read_bytes()
        _,body=parse_normalized_document(content.decode('utf-8'),frontmatter_keys=FULL_CORPUS_FRONTMATTER_KEYS)
        if any(s['document_id']!=doc or body[s['char_start']:s['char_end']]!=s['quoted_text'] for s in spans):raise ValueError('evidence verification failed')
        indexed=session.table.search().where(f'cik = {cik} AND fiscal_year = {fy}').select(['chunk_uid','document_id','ordinal','char_start','char_end']).limit(4096).to_arrow().to_pylist()
        if not indexed or len(indexed)>=4096 or any(c['document_id']!=doc for c in indexed):raise ValueError('invalid filing scope')
        indexed.sort(key=lambda x:x['ordinal'])
        if len({x['ordinal'] for x in indexed})!=len(indexed):raise ValueError('duplicate ordinal')
        chunks=overlap_chunks(body,tokenizer,doc)
        if not chunks or len(chunks)>=4096:raise ValueError('overlap filing too large')
        names_for_company=company_name_variants(names(cik))
        def clean(q):return scope_cleaned_query(q,company_name_keys=names_for_company,cik_filtered=True,fiscal_year_filtered=True)
        def ranking(q,full_vectors=None):
            cq=clean(q);scores=bm25_scores(cq,[c['text'] for c in chunks]);selected=candidate_indices(scores)
            qvec=encode_queries(QWEN3_EMBEDDING,session.model,[cq],batch_size=1)[0]
            if full_vectors is None:
                vec=encode_passages(QWEN3_EMBEDDING,session.model,[chunks[j]['text'] for j in selected],batch_size=4)
                similarities=vec@qvec;pos={j:i for i,j in enumerate(selected)}
            else: similarities=full_vectors@qvec;pos={j:j for j in selected}
            order=sorted(selected,key=lambda j:(-scores[j],-float(similarities[pos[j]]),j))[:10]
            return [chunks[j] for j in order],qvec
        question=row['question_text'];old=retriever.retrieve(question,k=10,cik=cik,fiscal_year=fy)
        if not old or any(x.document_id!=doc for x in old):raise ValueError('baseline scope mismatch')
        old_rows=[as_range(x) for x in old];expanded,selected=expand_neighbors(old,indexed)
        p=byid.get(qid);full_vectors=None
        if p:
            if hashlib.sha256(content).hexdigest()!=p['source_file_sha256'] or body[p['char_start']:p['char_end']]!=p['word']:
                raise ValueError('synthetic probe source mismatch')
            full_vectors=encode_passages(QWEN3_EMBEDDING,session.model,[c['text'] for c in chunks],batch_size=8)
        alternative,_=ranking(question,full_vectors)
        alt_ranges=[{'document_id':doc,'char_start':c['char_start'],'char_end':c['char_end']} for c in alternative]
        actual.append({'id':qid,'baseline':score_spans(spans,old_rows),'neighbors':score_spans(spans,expanded),
                       'overlap':score_spans(spans,alt_ranges),'baseline_cost':cost(old_rows,len(old_rows)),
                       'neighbors_cost':cost([indexed[i] for i in sorted(selected)],len(selected)),
                       'overlap_cost':cost(alt_ranges,len(alt_ranges)),'baseline_index_chunks':len(indexed),'overlap_index_chunks':len(chunks)})
        if p:
            a,b,cs,ce=p['char_start'],p['char_end'],p['context_start'],p['context_end'];q=p['question']
            if not any(left['char_end']==p['original_cut'] and right['char_start']==p['original_cut'] for left,right in zip(indexed,indexed[1:])):raise ValueError('target cut not in index')
            old_bm=retriever.retrieve(q,k=10,cik=cik,fiscal_year=fy)
            old_dense=session.retriever.retrieve(clean(q),k=10,cik=cik,fiscal_year=fy)
            bm_exp,bm_sel=expand_neighbors(old_bm,indexed);dense_exp,dense_sel=expand_neighbors(old_dense,indexed)
            alt_bm,qvec=ranking(q,full_vectors);similarities=full_vectors@qvec
            dense_order=sorted(range(len(chunks)),key=lambda j:(-float(similarities[j]),j))[:10]
            synthetic.append({'id':p['id'],'word':p['word'],'scores':{
                'bm25':score_ranked([as_range(x) for x in old_bm],a,b,cs,ce),
                'bm25_neighbors':score_ranked(bm_exp,a,b,cs,ce),'bm25_overlap':score_ranked(alt_bm,a,b,cs,ce),
                'dense':score_ranked([as_range(x) for x in old_dense],a,b,cs,ce),
                'dense_neighbors':score_ranked(dense_exp,a,b,cs,ce),'dense_overlap':score_ranked([chunks[j] for j in dense_order],a,b,cs,ce)},
                'context_possible':{'baseline':any(c['char_start']<=cs and c['char_end']>=ce for c in indexed),
                                    'overlap':any(c['char_start']<=cs and c['char_end']>=ce for c in chunks)},
                'cost':{'bm25':cost([as_range(x) for x in old_bm],len(old_bm)),
                        'bm25_neighbors':cost([indexed[i] for i in sorted(bm_sel)],len(bm_sel)),
                        'bm25_overlap':cost(alt_bm,len(alt_bm))}})
        print(f'Completed {n}/50 filings; {len(synthetic)}/12 probes',flush=True)
    if len(actual)!=50 or len(synthetic)!=12:raise ValueError('incomplete populations')
    synthetic_summary={arm:{k:sum(r['scores'][arm][k] is not None for r in synthetic) for k in ('word_rank','context_half_rank','context_full_rank')} for arm in ('bm25','bm25_neighbors','bm25_overlap','dense','dense_neighbors','dense_overlap')}
    actual_summary={}
    for arm in ('baseline','neighbors','overlap'):
        m=[r[arm] for r in actual]
        actual_summary[arm]={'n':len(m),'recall_at_5':sum(x['recall_at_5'] for x in m)/len(m),
            'recall_at_10':sum(x['recall_at_10'] for x in m)/len(m),'full_coverage_at_10':sum(x['full_coverage_at_10'] for x in m),
            'mrr_at_10':sum(x['mrr_at_10'] for x in m)/len(m),
            'mean_unique_source_chars':sum(r[f'{arm}_cost']['unique_source_chars'] for r in actual)/len(actual),
            'mean_returned_chunks':sum(r[f'{arm}_cost']['returned_chunks'] for r in actual)/len(actual)}
    report={'classification':'EXPOSED DEV, synthetic boundary probes and silver narrative labels; not independent',
        'source_registry_sha256':hashlib.sha256(source).hexdigest(),'synthetic_dataset_sha256':hashlib.sha256(probe_bytes).hexdigest(),
        'synthetic_summary':synthetic_summary,'narrative_summary':actual_summary,'synthetic_results':synthetic,'narrative_results':actual,
        'index_chunks_baseline':sum(r['baseline_index_chunks'] for r in actual),'index_chunks_overlap':sum(r['overlap_index_chunks'] for r in actual),
        'production_store_metadata_unchanged':session.inventory_before==store_inventory(),'provider_calls':0,'protected_test_opened':False,
        'elapsed_seconds':time.monotonic()-start,
        'limitations':['synthetic questions use unique boundary words by construction; results are not unbiased accuracy',
          'context windows are mechanical; 50 narrative labels are automated silver and development-exposed',
          'neighbor expansion modeled by source offsets; not implemented or tested in live output guard or generation',
          'context size is source character coverage, not model tokens, real prompt size or latency',
          'overlap combines 32 BGE-token overlap with word-safe edges; effects not separately attributable',
          'Qwen dense full overlap only tested on 12 synthetic questions',
          'baseline stored vectors BF16-compute vs fresh float32 overlap vectors',
          'index supplied exact CIK/year scope; no company selection or end-to-end answer',
          'metadata inventory is not a full-byte hash']}
    with OUTPUT.open('x',encoding='utf-8') as h:json.dump(report,h,indent=2);h.write('\n')
    print(json.dumps({k:report[k] for k in ('synthetic_summary','narrative_summary','index_chunks_baseline','index_chunks_overlap','production_store_metadata_unchanged','elapsed_seconds')}))

if __name__=='__main__':main()
