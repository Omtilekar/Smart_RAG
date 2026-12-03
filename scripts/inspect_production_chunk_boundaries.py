"""Read-only DEV-filing chunk boundary diagnostic; no model or TEST content."""
from __future__ import annotations
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.inspect_production_embedding_sample import PAIRS
OUTPUT=ROOT/'reports/production_chunk_boundaries_sample_2026_12_01.json'

def classify_boundary(body,left,right):
    end=left['char_end'];start=right['char_start']
    if not (0<end<=start<len(body)):return {'valid':False}
    gap=body[end:start]
    before=body[end-1];after=body[start]
    word_split=not gap and before.isalnum() and after.isalnum()
    # A punctuation-based signal, not sentence parsing or evidence adequacy.
    potential_mid_sentence=before not in '.!?' and (after.islower() or after.isdigit())
    return {'valid':True,'gap_length':len(gap),'word_split':word_split,
            'potential_mid_sentence':potential_mid_sentence}

def main():
    if OUTPUT.exists():raise SystemExit('result exists; refusing overwrite')
    from src.eval.local_runtime_boundary import allow_existing_lancedb_noop,install_boundary
    from src.eval.local_session_5_1w import protected_roots,protected_test_path,store_inventory,set_offline_env
    from src.index.lancedb_index_full import open_database,open_chunk_table_read_only
    from src.retrieval.production import load_production_contract
    from src.storage import get_storage
    from src.chunk.fixed_window import parse_normalized_document
    from src.normalize.edgar_markdown import FULL_CORPUS_FRONTMATTER_KEYS
    set_offline_env(); before=store_inventory();install_boundary(protected_roots=protected_roots(ROOT),protected_test=protected_test_path())
    contract=load_production_contract(ROOT); storage=get_storage()
    index=storage.index_dir_full(contract.phase_4_1_config_hash,contract.chunk_config_hash,contract.embedding_model,contract.embedding_model_revision)
    with allow_existing_lancedb_noop(index,approved_root=index,approved_callers=(main.__code__,)):
        table=open_chunk_table_read_only(open_database(index))
    records=[]
    for cik,year in PAIRS:
        rows=table.search().where(f'cik = {cik} AND fiscal_year = {year}').select(['document_id','ordinal','char_start','char_end','text']).limit(4096).to_arrow().to_pylist()
        if not rows or len(rows)>=4096:raise ValueError('filing slice missing or truncated')
        docs={}
        for row in rows:docs.setdefault(row['document_id'],[]).append(row)
        for doc,items in docs.items():
            items.sort(key=lambda r:r['ordinal'])
            p=ROOT/'artifacts/normalized_full'/contract.phase_4_1_config_hash/(Path(doc).stem+'.md')
            with p.open('r',encoding='utf-8',newline='') as f:_,body=parse_normalized_document(f.read(),frontmatter_keys=FULL_CORPUS_FRONTMATTER_KEYS)
            offsets=sum(body[r['char_start']:r['char_end']]==r['text'] for r in items)
            bs=[classify_boundary(body,a,b) for a,b in zip(items,items[1:])]
            records.append({'document_id':doc,'chunks':len(items),'matching_offsets':offsets,'boundaries':len(bs),
                'invalid_boundaries':sum(not b['valid'] for b in bs),
                'word_splits':sum(b.get('word_split',False) for b in bs),
                'potential_mid_sentence':sum(b.get('potential_mid_sentence',False) for b in bs)})
    result={'selection':'eight 5.1v DEV filing slices; not random','filings':len(records),
            'chunks':sum(r['chunks'] for r in records),'matching_offsets':sum(r['matching_offsets'] for r in records),
            'boundaries':sum(r['boundaries'] for r in records),'invalid_boundaries':sum(r['invalid_boundaries'] for r in records),
            'word_splits':sum(r['word_splits'] for r in records),'potential_mid_sentence':sum(r['potential_mid_sentence'] for r in records),
            'note':'punctuation/lowercase heuristic is not a sentence parser and can misclassify tables and abbreviations',
            'production_store_metadata_unchanged':before==store_inventory(),'records':records}
    with OUTPUT.open('x',encoding='utf-8') as f:json.dump(result,f,indent=2);f.write('\n')
    print(json.dumps({k:v for k,v in result.items() if k!='records'}))

if __name__=='__main__':main()
