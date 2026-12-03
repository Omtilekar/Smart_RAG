import pytest
from scripts.compare_word_safe_chunks_dev import word_safe_chunks


def tokenizer(text, **kwargs):
    return {'offset_mapping':[(i,i+1) for i,c in enumerate(text) if not c.isspace()]}


def test_word_safe_fixed_windows_keep_content_without_overlap():
    body=('x '*254)+'dividends '+'and rest'
    chunks=word_safe_chunks(body,tokenizer,'doc')
    assert len(chunks)==2
    assert chunks[0]['text'].rstrip().endswith('x')
    assert chunks[1]['text'].startswith('dividends')
    assert chunks[0]['char_end']<=chunks[1]['char_start']
    assert ''.join(c for chunk in chunks for c in chunk['text'] if not c.isspace())==''.join(c for c in body if not c.isspace())


def test_extremely_long_word_fails_closed():
    with pytest.raises(ValueError):
        word_safe_chunks('x'*600,tokenizer,'doc')


def test_empty_source():
    assert word_safe_chunks('',tokenizer,'doc')==[]
