from types import SimpleNamespace
from scripts.compare_context_strategies_dev import cost, expand_neighbors, overlap_chunks


def test_neighbor_expansion_stays_in_document_and_deduplicates():
    indexed=[{'chunk_uid':'a','document_id':'doc','char_start':0,'char_end':10},
             {'chunk_uid':'b','document_id':'doc','char_start':11,'char_end':20},
             {'chunk_uid':'c','document_id':'other','char_start':0,'char_end':4}]
    ranked=[SimpleNamespace(chunk_uid='a',document_id='doc'),SimpleNamespace(chunk_uid='b',document_id='doc')]
    windows,indices=expand_neighbors(ranked,indexed)
    assert windows==[{'document_id':'doc','char_start':0,'char_end':20}]*2
    assert indices=={0,1}
    assert cost([indexed[i] for i in indices],len(indices))['unique_source_chars']==19


def test_overlap_keeps_whole_words_and_overlaps():
    def tokenizer(text,**kwargs):return {'offset_mapping':[(i,i+1) for i,c in enumerate(text) if not c.isspace()]}
    body=('x '*254)+'dividends '+('y '*300)
    chunks=overlap_chunks(body,tokenizer,'doc')
    assert len(chunks)>1 and chunks[0]['char_end']>chunks[1]['char_start']
    assert all(not (c['char_start']>0 and body[c['char_start']-1].isalnum() and body[c['char_start']].isalnum()) for c in chunks)
    assert all(not (c['char_end']<len(body) and body[c['char_end']-1].isalnum() and body[c['char_end']].isalnum()) for c in chunks)


def test_cost_counts_unique_and_repeated_characters():
    assert cost([{'char_start':0,'char_end':10},{'char_start':5,'char_end':15}],2)=={
        'returned_chunks':2,'total_window_chars':20,'unique_source_chars':15,'repeated_window_chars':5}
