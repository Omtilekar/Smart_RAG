import re
from scripts.compare_chunk_strategies_dev import candidate_chunks, score_spans


def tokenizer(text, **kwargs):
    return {'offset_mapping': [(m.start(),m.end()) for m in re.finditer(r'\S+',text)]}


def test_candidate_windows_overlap_and_stay_inside_sections():
    body='## Item 1\n' + ' '.join(['word']*700) + '\n## Item 2\n' + ' '.join(['other']*300)
    chunks=candidate_chunks(body,tokenizer,'doc')
    assert len(chunks)>4
    assert all(c['text']==body[c['char_start']:c['char_end']] for c in chunks)
    assert all(not ('## Item 2' in c['text'] and c['section']=='item_1') for c in chunks)
    first=[c for c in chunks if c['section']=='item_1']
    assert first[1]['char_start'] < first[0]['char_end']


def test_word_edge_expansion_does_not_split_subwords():
    def subword_tokenizer(text, **kwargs):
        return {'offset_mapping':[(i,i+1) for i,c in enumerate(text) if not c.isspace()]}
    body='## Item 1\n'+'a'*260+' '+'b'*300
    chunks=candidate_chunks(body,subword_tokenizer,'doc')
    assert all(not (c['char_start']>0 and body[c['char_start']-1].isalnum() and body[c['char_start']].isalnum()) for c in chunks)
    assert all(not (c['char_end']<len(body) and body[c['char_end']-1].isalnum() and body[c['char_end']].isalnum()) for c in chunks)


def test_span_score_treats_equivalent_spans_as_one_group():
    spans=[{'document_id':'doc','char_start':10,'char_end':20,'evidence_group_id':'g'},
           {'document_id':'doc','char_start':40,'char_end':50,'evidence_group_id':'g'}]
    ranked=[{'document_id':'doc','char_start':35,'char_end':55}]
    result=score_spans(spans,ranked)
    assert result['groups']==1 and result['recall_at_10']==1 and result['mrr_at_10']==1
