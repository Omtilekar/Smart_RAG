"""Bounded, exposed DEV chunking ablation. No production writes or generation."""
from __future__ import annotations
import hashlib,json,os,sys,time
from collections import defaultdict
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.inspect_production_embedding_sample import PAIRS
from scripts.evaluate_financebench_pdf_components import candidate_indices

DATASET=ROOT/'eval_datasets/rag_quality_5_1y/candidate_registry.json'
OUTPUT=ROOT/'reports/chunking_ablation_dev_2026_12_01.json'


def candidate_chunks(body,tokenizer,document_id):
    """Section-bounded 256-token windows, about 64-token overlap and safe word edges."""
    from src.chunk.fixed_window import split_body_into_sections
    result=[]
    for section,_,section_start,section_end in split_body_into_sections(body):
        text=body[section_start:section_end]
        offsets=tokenizer(text,add_special_tokens=False,return_offsets_mapping=True,truncation=False)['offset_mapping']
        offsets=[(a+section_start,b+section_start) for a,b in offsets if b>a]
        start=0
        while start<len(offsets):
            end=min(start+256,len(offsets))
            if end<len(offsets):
                for candidate in range(end,start+191,-1):
                    char_end=offsets[candidate-1][1]
                    if body[char_end-1] in '.!?' and (char_end==section_end or body[char_end:char_end+1].isspace()):
                        end=candidate;break
            c0=offsets[start][0];c1=offsets[end-1][1]
            while c0>section_start and body[c0-1].isalnum() and body[c0].isalnum():c0-=1
            while c1<section_end and body[c1-1].isalnum() and body[c1].isalnum():c1+=1
            result.append({'document_id':document_id,'char_start':c0,'char_end':c1,'text':body[c0:c1],'section':section})
            if end==len(offsets):break
            next_start=end-64
            if next_start<=start:raise ValueError('window did not advance')
            start=next_start
    return result


def score_spans(spans,ranked,k=10):
    """Use the same >=50% overlap rule for both chunk strategies."""
    from src.eval.scoring_5_1w import evidence_groups,_span_hits
    from types import SimpleNamespace
    groups=evidence_groups({'gold_evidence_spans':spans})
    if not groups:raise ValueError('missing evidence')
    best=[]
    for alternatives in groups.values():
        ranks=[i for i,r in enumerate(ranked,1) if any(_span_hits(s,SimpleNamespace(**r)) for s in alternatives)]
        best.append(min(ranks) if ranks else None)
    return {'groups':len(best),'first_ranks':best,'recall_at_5':sum(x is not None and x<=5 for x in best)/len(best),
            'recall_at_10':sum(x is not None and x<=k for x in best)/len(best),
            'full_coverage_at_10':all(x is not None and x<=k for x in best),
            'mrr_at_10':1/min(x for x in best if x is not None and x<=k) if any(x is not None and x<=k for x in best) else 0.0}


def main(ids=None, output=OUTPUT, chunk_fn=candidate_chunks,
         alternative_description='section-aware BGE 256-token windows, ~64 token overlap, prefer sentence endings in final 25%, expand word edges'):
    if output.exists():raise SystemExit('output exists; refusing overwrite')
    for name in ('HF_HUB_OFFLINE','TRANSFORMERS_OFFLINE','HF_HUB_DISABLE_TELEMETRY','DO_NOT_TRACK'):
        os.environ[name]='1'
    source=DATASET.read_bytes(); registry=json.loads(source)['rows']
    ids=ids or [f'cand-B-{n:03}' for n in range(1,9)]
    rows={r['question_id']:r for r in registry if r['question_id'] in ids}
    if len(rows)!=len(ids) or len(set(ids))!=len(ids):raise ValueError('sample identity mismatch')
    if len(ids)==8 and {(r['cik'],r['fiscal_year']) for r in rows.values()}!=set(PAIRS):raise ValueError('filing identity mismatch')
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
    session=open_read_only_session()
    tokenizer=AutoTokenizer.from_pretrained(MODEL_REPO,revision=MODEL_REVISION,local_files_only=True)
    names=lazy_registrant_names(lambda:ROOT/'data/xbrl.duckdb')
    baseline=InFilterLexicalRetriever(session.retriever,names_for_cik=names)
    outputs=[]
    for qid in ids:
        row=rows[qid];cik=row['cik'];year=row['fiscal_year'];question=row['question_text'];spans=row['gold_evidence_spans']
        if any(s['document_id']!=spans[0]['document_id'] for s in spans):raise ValueError('multi-document evidence unsupported')
        doc=spans[0]['document_id']
        path=ROOT/'artifacts/normalized_full'/session.contract.phase_4_1_config_hash/(Path(doc).stem+'.md')
        with path.open('r',encoding='utf-8',newline='') as h:_,body=parse_normalized_document(h.read(),frontmatter_keys=FULL_CORPUS_FRONTMATTER_KEYS)
        for span in spans:
            if body[span['char_start']:span['char_end']]!=span['quoted_text']:raise ValueError('evidence does not match source body')
        t0=time.monotonic();orig=baseline.retrieve(question,k=10,cik=cik,fiscal_year=year);base_time=time.monotonic()-t0
        if not orig or any(x.document_id!=doc for x in orig):raise ValueError('baseline scope is not the gold document')
        base_rows=[{'document_id':x.document_id,'char_start':x.char_start,'char_end':x.char_end} for x in orig]
        t0=time.monotonic();chunks=chunk_fn(body,tokenizer,doc);chunk_time=time.monotonic()-t0
        if not chunks or len(chunks)>=4096:raise ValueError('alternative slice too large')
        clean=scope_cleaned_query(question,company_name_keys=company_name_variants(names(cik)),cik_filtered=True,fiscal_year_filtered=True)
        lexical=bm25_scores(clean,[x['text'] for x in chunks]);eligible=candidate_indices(lexical)
        t0=time.monotonic();q=encode_queries(QWEN3_EMBEDDING,session.model,[clean],batch_size=1)[0]
        vectors=encode_passages(QWEN3_EMBEDDING,session.model,[chunks[j]['text'] for j in eligible],batch_size=4)
        dense=vectors@q; order=sorted(range(len(eligible)),key=lambda i:(-lexical[eligible[i]],-float(dense[i]),eligible[i]))[:10]
        alt=[chunks[eligible[i]] for i in order];ranking_time=time.monotonic()-t0
        original_count=session.table.count_rows(filter=f'cik = {cik} AND fiscal_year = {year}')
        outputs.append({'question_id':qid,'cik':cik,'fiscal_year':year,'document_id':doc,
            'evidence_groups':len({s.get('evidence_group_id',str(i)) for i,s in enumerate(spans)}),
            'baseline':score_spans(spans,base_rows),'alternative':score_spans(spans,alt),
            'baseline_chunk_count':original_count,'alternative_chunk_count':len(chunks),
            'alternative_total_chunk_characters':sum(len(c['text']) for c in chunks),
            'alternative_word_split_edges':sum((c['char_start']>0 and body[c['char_start']-1].isalnum() and body[c['char_start']].isalnum()) or (c['char_end']<len(body) and body[c['char_end']-1].isalnum() and body[c['char_end']].isalnum()) for c in chunks),
            'alternative_overlap_characters':sum(max(0,a['char_end']-b['char_start']) for a,b in zip(chunks,chunks[1:])),
            'source_body_characters':len(body),'alternative_chunks_encoded':len(eligible),
            'baseline_retrieval_s':base_time,'alternative_chunking_s':chunk_time,'alternative_query_and_partial_encoding_s':ranking_time,
            'alternative_returned_spans':[[c['char_start'],c['char_end']] for c in alt]})
        print(f'Completed {len(outputs)}/{len(ids)} {qid}',flush=True)
    summary={}
    for arm in ('baseline','alternative'):
        m=[r[arm] for r in outputs]
        summary[arm]={'n':len(m),'recall_at_5':sum(x['recall_at_5'] for x in m)/len(m),
                      'recall_at_10':sum(x['recall_at_10'] for x in m)/len(m),
                      'full_coverage_at_10':sum(x['full_coverage_at_10'] for x in m),
                      'mrr_at_10':sum(x['mrr_at_10'] for x in m)/len(m)}
    report={'classification':'EXPOSED DEV; exploratory; no independence','dataset_sha256':hashlib.sha256(source).hexdigest(),
      'index_identity':session.contract.index_identity_hash,'selection':f'{len(ids)} preselected exposed 5.1v narrative cases',
      'baseline':'production indexed 256 BGE-token fixed, no overlap; scoped BM25 with Qwen dense ties',
      'alternative':alternative_description,
      'scoring':'same >=50% character overlap by evidence group; excludes historical chunk UID credit for fairness',
      'same_query':True,'baseline_vector_precision':'historical BF16 compute float32 stored',
      'alternative_vector_precision':'fresh float32 Qwen','n':len(outputs),'summary':summary,'results':outputs,
      'production_store_metadata_unchanged':store_inventory()==session.inventory_before,'provider_calls':0,'protected_test_opened':False,
      'limitations':['developer-exposed cases are not a representative independent sample',
      'automated silver evidence labels, not independently reviewed',
      'gold filing provided to retrieval, not end-to-end','PDF tables not restored',
      'only top-10 lexical candidate groups encoded to break ties, not full alternative index',
      'timings include different startup and on-demand preprocessing, not comparable as production latency',
      'metadata inventory not content hash']}
    with output.open('x',encoding='utf-8') as f:json.dump(report,f,indent=2);f.write('\n')
    print(json.dumps({k:report[k] for k in ('n','summary','production_store_metadata_unchanged')}))

if __name__=='__main__':main()
