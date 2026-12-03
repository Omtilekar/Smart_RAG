"""Read-only production vector/text spot check; no generation or protected TEST."""
from __future__ import annotations
import json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
OUTPUT=ROOT/'reports/production_embedding_sample_2026_12_01.json'
PAIRS=((1331463,2020),(901491,2019),(55785,2019),(51644,2020),(868278,2017),(1395937,2020),(1130713,2019),(1333493,2020))

def cosine_matrix(a,b):
    import numpy as np
    a=np.asarray(a,dtype=np.float32);b=np.asarray(b,dtype=np.float32)
    if a.ndim!=2 or b.ndim!=2 or a.shape[1]!=b.shape[1]:raise ValueError('vector dimensions invalid')
    an=np.linalg.norm(a,axis=1);bn=np.linalg.norm(b,axis=1)
    if not np.isfinite(a).all() or not np.isfinite(b).all() or (an==0).any() or (bn==0).any():raise ValueError('invalid vectors')
    return (a/an[:,None])@(b/bn[:,None]).T

def main():
    if OUTPUT.exists():raise SystemExit('result exists; refusing overwrite')
    from src.eval.local_session_5_1w import open_read_only_session,store_inventory
    from src.embeddings.model_registry import encode_passages,QWEN3_EMBEDDING
    from src.chunk.fixed_window import parse_normalized_document
    from src.normalize.edgar_markdown import FULL_CORPUS_FRONTMATTER_KEYS
    import numpy as np
    session=open_read_only_session()
    chunks=[]; files={}
    for cik,year in PAIRS:
        where=f'cik = {cik} AND fiscal_year = {year}'
        rows=session.table.search().where(where).select(['chunk_uid','document_id','ordinal','text','char_start','char_end','vector']).limit(4096).to_arrow().to_pylist()
        if not rows or len(rows)>=4096:raise ValueError(f'missing or truncated filing slice {cik}/{year}')
        rows.sort(key=lambda r:(r['document_id'],r['ordinal']))
        for i in sorted({0,len(rows)//2,len(rows)-1}):
            row=rows[i]; doc=row['document_id']; file_id=Path(doc).stem
            if file_id not in files:
                p=ROOT/'artifacts/normalized_full'/session.contract.phase_4_1_config_hash/(file_id+'.md')
                with p.open('r',encoding='utf-8',newline='') as f:_,body=parse_normalized_document(f.read(),frontmatter_keys=FULL_CORPUS_FRONTMATTER_KEYS)
                files[file_id]=body
            body=files[file_id]
            row['text_matches_source_offset']=(body[row['char_start']:row['char_end']]==row['text'])
            row['cik']=cik;row['fiscal_year']=year
            chunks.append(row)
    stored=np.asarray([r['vector'] for r in chunks],dtype=np.float32)
    start=time.monotonic()
    fresh=encode_passages(QWEN3_EMBEDDING,session.model,[r['text'] for r in chunks],batch_size=4)
    similarities=cosine_matrix(stored,fresh)
    diagonal=np.diag(similarities)
    norm=np.linalg.norm(stored,axis=1)
    individual=[]
    for i,r in enumerate(chunks):
        individual.append({'chunk_uid':r['chunk_uid'],'document_id':r['document_id'],'ordinal':r['ordinal'],
                           'text_matches_source_offset':r['text_matches_source_offset'],
                           'stored_l2_norm':float(norm[i]),'cosine_to_fresh_same_text':float(diagonal[i]),
                           'best_match_in_sample_is_same_row':bool(np.argmax(similarities[i])==i),
                           'max_abs_component_difference':float(np.max(np.abs(stored[i]-fresh[i])))})
    after=store_inventory()
    report={'selection':'first, middle and last indexed chunks of eight 5.1v DEV filing slices; not a random sample',
            'model_repository':QWEN3_EMBEDDING.repository,'model_revision':QWEN3_EMBEDDING.revision,
            'index_identity':session.contract.index_identity_hash,'filings':len(PAIRS),'chunks':len(chunks),
            'text_offsets_matching':sum(r['text_matches_source_offset'] for r in chunks),
            'cosine_min':float(diagonal.min()),'cosine_median':float(np.median(diagonal)),
            'cosine_max':float(diagonal.max()),'same_row_top1':sum(x['best_match_in_sample_is_same_row'] for x in individual),
            'stored_norm_min':float(norm.min()),'stored_norm_max':float(norm.max()),
            'production_store_metadata_unchanged':after==session.inventory_before,
            'provider_calls':0,'protected_test_opened':False,'elapsed_seconds':time.monotonic()-start,
            'limitations':['small non-random DEV sample cannot prove whole-index correctness',
                           'fresh float32 vs historical BF16 computation can introduce numerical differences',
                           'store inventory compares file metadata, not bytes'],
            'samples':individual}
    OUTPUT.parent.mkdir(exist_ok=True)
    with OUTPUT.open('x',encoding='utf-8') as f:json.dump(report,f,indent=2);f.write('\n')
    print(json.dumps({k:report[k] for k in ('filings','chunks','text_offsets_matching','cosine_min','cosine_median','cosine_max','same_row_top1','stored_norm_min','stored_norm_max','production_store_metadata_unchanged')}))

if __name__=='__main__':main()
