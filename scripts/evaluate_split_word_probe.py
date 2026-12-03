"""Compare lexical and dense retrieval on synthetic split-word DEV probes."""
from __future__ import annotations
import hashlib,json,os,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.build_split_word_probe import OUTPUT as DATASET
from scripts.compare_word_safe_chunks_dev import word_safe_chunks
OUTPUT=ROOT/'reports/synthetic_split_word_probe_2026_12_01.json'


def score_ranked(rows,start,end,context_start,context_end):
    word_rank=next((i for i,c in enumerate(rows,1) if c['char_start']<=start and c['char_end']>=end),None)
    full_context_rank=next((i for i,c in enumerate(rows,1) if c['char_start']<=context_start and c['char_end']>=context_end),None)
    partial_context_rank=next((i for i,c in enumerate(rows,1) if max(0,min(c['char_end'],context_end)-max(c['char_start'],context_start))/(context_end-context_start)>=0.5),None)
    return {'word_rank':word_rank,'context_half_rank':partial_context_rank,'context_full_rank':full_context_rank}


def main():
    if OUTPUT.exists():raise SystemExit('result exists; refusing overwrite')
    for name in ('HF_HUB_OFFLINE','TRANSFORMERS_OFFLINE','HF_HUB_DISABLE_TELEMETRY','DO_NOT_TRACK'):os.environ[name]='1'
    payload=DATASET.read_bytes();data=json.loads(payload);probes=data['rows']
    if len(probes)!=12 or len({p['document_id'] for p in probes})!=12:raise ValueError('probe population mismatch')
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
    baseline=InFilterLexicalRetriever(session.retriever,names_for_cik=names)
    results=[];start=time.monotonic()
    for p in probes:
        if time.monotonic()-start>1800:raise TimeoutError('30 minute bound reached')
        cik,fy=p['cik'],p['fiscal_year'];doc=p['document_id'];word=p['word']
        source=ROOT/'artifacts/normalized_full'/session.contract.phase_4_1_config_hash/(Path(doc).stem+'.md')
        content=source.read_bytes()
        if hashlib.sha256(content).hexdigest()!=p['source_file_sha256']:raise ValueError('source hash changed')
        _,body=parse_normalized_document(content.decode('utf-8'),frontmatter_keys=FULL_CORPUS_FRONTMATTER_KEYS)
        a,b=p['char_start'],p['char_end'];cut=p['original_cut']
        if body[a:b]!=word or not a<cut<b:raise ValueError('target does not straddle boundary')
        where=f'cik = {cik} AND fiscal_year = {fy}'
        indexed=session.table.search().where(where).select(['document_id','ordinal','char_start','char_end']).limit(4096).to_arrow().to_pylist()
        if not indexed or len(indexed)>=4096 or any(r['document_id']!=doc for r in indexed):raise ValueError('unexpected indexed filing scope')
        indexed.sort(key=lambda x:x['ordinal'])
        if not any(left['char_end']==cut and right['char_start']==cut for left,right in zip(indexed,indexed[1:])):raise ValueError('reconstructed boundary differs from index')
        clean=scope_cleaned_query(p['question'],company_name_keys=company_name_variants(names(cik)),cik_filtered=True,fiscal_year_filtered=True)
        old_bm=baseline.retrieve(p['question'],k=10,cik=cik,fiscal_year=fy)
        old_dense=session.retriever.retrieve(clean,k=10,cik=cik,fiscal_year=fy)
        new=word_safe_chunks(body,tokenizer,doc)
        if len(new)!=len(indexed) or sum(c['char_start']<=a and c['char_end']>=b for c in new)!=1:
            raise ValueError('word-safe partition or count mismatch')
        if any(c['char_start']<=a and c['char_end']>=b for c in indexed):raise ValueError('baseline word unexpectedly intact')
        q=encode_queries(QWEN3_EMBEDDING,session.model,[clean],batch_size=1)[0]
        vectors=encode_passages(QWEN3_EMBEDDING,session.model,[c['text'] for c in new],batch_size=8)
        similarities=vectors@q
        dense_order=sorted(range(len(new)),key=lambda j:(-float(similarities[j]),j))
        lexical=bm25_scores(clean,[c['text'] for c in new])
        bm_order=sorted(range(len(new)),key=lambda j:(-lexical[j],-float(similarities[j]),j))
        old_bm_rows=[{'char_start':x.char_start,'char_end':x.char_end} for x in old_bm]
        old_dense_rows=[{'char_start':x.char_start,'char_end':x.char_end} for x in old_dense]
        arms={'baseline_bm25':old_bm_rows,'word_safe_bm25':[new[j] for j in bm_order[:10]],
              'baseline_dense':old_dense_rows,'word_safe_dense':[new[j] for j in dense_order[:10]]}
        scores={name:score_ranked(v,a,b,p['context_start'],p['context_end']) for name,v in arms.items()}
        results.append({'id':p['id'],'word':word,'source_dev_question_id':p['source_dev_question_id'],
            'document_id':doc,'chunk_count':len(new),'target_cut':cut,
            'baseline_full_context_possible':any(c['char_start']<=p['context_start'] and c['char_end']>=p['context_end'] for c in indexed),
            'word_safe_full_context_possible':any(c['char_start']<=p['context_start'] and c['char_end']>=p['context_end'] for c in new),
            'scores':scores})
        print(f'Completed {len(results)}/12 {p["id"]}',flush=True)
    arms=('baseline_bm25','word_safe_bm25','baseline_dense','word_safe_dense')
    summary={name:{key:sum(r['scores'][name][key] is not None for r in results) for key in ('word_rank','context_half_rank','context_full_rank')} for name in arms}
    report={'classification':'SYNTHETIC TARGETED DEVELOPMENT-EXPOSED, NOT INDEPENDENT',
       'dataset_sha256':hashlib.sha256(payload).hexdigest(),'index_identity':session.contract.index_identity_hash,
       'n':len(results),'summary':summary,'results':results,'elapsed_seconds':time.monotonic()-start,
       'production_store_metadata_unchanged':store_inventory()==session.inventory_before,
       'provider_calls':0,'protected_test_opened':False,
       'limitations':['questions deliberately repeat a known unique split word, structurally favoring word-safe lexical retrieval',
       'source text confirms occurrence, not that synthetic question has a useful or correct financial answer',
       'context windows are mechanical, not human-reviewed evidence',
       'filing and year are supplied; no company selection or answer generation is evaluated',
       '12 exposed filings are not a representative or independent sample',
       'alternative float32 embeddings versus historical BF16-compute stored vectors',
       'production store inventory compares metadata, not complete file contents']}
    with OUTPUT.open('x',encoding='utf-8') as h:json.dump(report,h,indent=2);h.write('\n')
    print(json.dumps({k:report[k] for k in ('n','summary','production_store_metadata_unchanged','elapsed_seconds')}))

if __name__=='__main__':main()
