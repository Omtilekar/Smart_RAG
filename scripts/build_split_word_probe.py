"""Create source-verified, synthetic and development-exposed split-word probes."""
from __future__ import annotations
import collections,hashlib,json,os,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.compare_chunk_strategies_dev import DATASET
OUTPUT=ROOT/'eval_datasets/synthetic_split_word_probe_2026_12_01.json'

def probe_for_document(body,offsets):
    from src.chunk.fixed_window import compute_token_windows
    windows=compute_token_windows(len(offsets),window_size=256,stride=256)
    words=list(re.finditer(r'(?<![A-Za-z0-9])[A-Za-z]{7,24}(?![A-Za-z0-9])',body))
    counts=collections.Counter(m.group().casefold() for m in words)
    widx=0
    for a,b in zip(windows,windows[1:]):
        x=offsets[a[1]-1][1];y=offsets[b[0]][0]
        if x!=y:continue
        while widx<len(words) and words[widx].end()<=x:widx+=1
        if widx>=len(words):break
        m=words[widx]
        if m.start()<x<m.end() and not m.group().isupper() and counts[m.group().casefold()]==1:
            return {'word':m.group(),'char_start':m.start(),'char_end':m.end(),'original_cut':x,
                    'context_start':max(0,m.start()-80),'context_end':min(len(body),m.end()+80)}
    return None


def main():
    if OUTPUT.exists():raise SystemExit('dataset already exists')
    for k in ('HF_HUB_OFFLINE','TRANSFORMERS_OFFLINE'):os.environ[k]='1'
    from transformers import AutoTokenizer
    from src.embeddings.bge import MODEL_REPO,MODEL_REVISION
    from src.chunk.fixed_window import parse_normalized_document
    from src.normalize.edgar_markdown import FULL_CORPUS_FRONTMATTER_KEYS
    from src.retrieval.production import load_production_contract
    data=DATASET.read_bytes();rows={r['question_id']:r for r in json.loads(data)['rows']}
    contract=load_production_contract(ROOT)
    root=ROOT/'artifacts/normalized_full'/contract.phase_4_1_config_hash
    tokenizer=AutoTokenizer.from_pretrained(MODEL_REPO,revision=MODEL_REVISION,local_files_only=True)
    probes=[]
    for i in range(1,51):
        row=rows[f'cand-B-{i:03}'];doc=row['gold_evidence_spans'][0]['document_id']
        path=root/(Path(doc).stem+'.md')
        data_bytes=path.read_bytes()
        _,body=parse_normalized_document(data_bytes.decode('utf-8'),frontmatter_keys=FULL_CORPUS_FRONTMATTER_KEYS)
        offsets=[(a,b) for a,b in tokenizer(body,add_special_tokens=False,return_offsets_mapping=True,truncation=False)['offset_mapping'] if b>a]
        found=probe_for_document(body,offsets)
        if not found:continue
        word=found['word']
        probes.append({'id':f'split-word-{len(probes)+1:03}','source_dev_question_id':row['question_id'],
            'document_id':doc,'cik':row['cik'],'fiscal_year':row['fiscal_year'],
            'question':f'What does this filing report about {word}?',
            'source_file_sha256':hashlib.sha256(data_bytes).hexdigest(),**found})
        if len(probes)==12:break
    if len(probes)!=12:raise ValueError('fewer than 12 eligible filing probes')
    payload={'classification':'SYNTHETIC DEVELOPMENT-EXPOSED; not independently authored','selection':
        'first 12 of 50 exposed DEV filings with a split 7-24 ASCII-letter word occurring once in that filing; reject all-uppercase words',
        'purpose':'tests retrieval of deliberately queried split words, not semantic answer correctness',
        'source_registry_sha256':hashlib.sha256(data).hexdigest(),'rows':probes}
    with OUTPUT.open('x',encoding='utf-8') as h:json.dump(payload,h,indent=2);h.write('\n')
    print('Prepared',len(probes),'synthetic probes')

if __name__=='__main__':main()
