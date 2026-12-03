"""Compare fixed, zero-overlap word-safe chunks on 50 exposed DEV questions."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.chunk.fixed_window import compute_token_windows
from scripts.compare_chunk_strategies_dev import main


def word_safe_chunks(body,tokenizer,document_id):
    """Keep original fixed windows, shifting only mid-alphanumeric boundaries left."""
    offsets=tokenizer(body,add_special_tokens=False,return_offsets_mapping=True,truncation=False)['offset_mapping']
    offsets=[(a,b) for a,b in offsets if b>a]
    windows=compute_token_windows(len(offsets),window_size=256,stride=256)
    spans=[[offsets[start][0],offsets[end-1][1]] for start,end in windows]
    for left,right in zip(spans,spans[1:]):
        end,start=left[1],right[0]
        if end==start and 0<end<len(body) and body[end-1].isalnum() and body[end].isalnum():
            cut=end
            while cut>0 and body[cut-1].isalnum():cut-=1
            if cut<=left[0]:
                raise ValueError('word exceeds available fixed window; manual handling required')
            left[1]=right[0]=cut
    result=[]
    for start,end in spans:
        if end<=start:raise ValueError('empty chunk after word-boundary adjustment')
        if ((start>0 and body[start-1].isalnum() and body[start].isalnum()) or
            (end<len(body) and body[end-1].isalnum() and body[end].isalnum())):
            raise ValueError('unresolved alphanumeric split')
        result.append({'document_id':document_id,'char_start':start,'char_end':end,'text':body[start:end]})
    if any(a['char_end']>b['char_start'] for a,b in zip(result,result[1:])):
        raise ValueError('word-safe chunks overlap')
    return result


if __name__=='__main__':
    main([f'cand-B-{n:03}' for n in range(1,51)],
         ROOT/'reports/chunking_word_safe_dev_50_2026_12_01.json',
         chunk_fn=word_safe_chunks,
         alternative_description='fixed 256-BGE-token windows, zero overlap; shift alphanumeric splits left to word boundaries')
