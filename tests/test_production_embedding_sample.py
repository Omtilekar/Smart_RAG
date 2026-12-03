import numpy as np
import pytest
from scripts.inspect_production_embedding_sample import cosine_matrix


def test_cosine_matrix_normalizes_and_compares_rows():
    result=cosine_matrix([[2,0],[0,3]],[[0,4],[5,0]])
    assert np.allclose(result,[[0,1],[1,0]])


def test_cosine_matrix_rejects_zero_and_invalid_vectors():
    with pytest.raises(ValueError):cosine_matrix([[0,0]],[[1,0]])
    with pytest.raises(ValueError):cosine_matrix([[float('nan'),0]],[[1,0]])
    with pytest.raises(ValueError):cosine_matrix([[1,0]],[[1,0,0]])


def test_boundary_signals_do_not_treat_whitespace_as_word_split():
    from scripts.inspect_production_chunk_boundaries import classify_boundary
    assert classify_boundary('abcd', {'char_end':2}, {'char_start':2})['word_split']
    assert not classify_boundary('ab cd', {'char_end':2}, {'char_start':3})['word_split']
    assert not classify_boundary('ab. Next', {'char_end':3}, {'char_start':4})['potential_mid_sentence']
    assert not classify_boundary('abcd', {'char_end':3}, {'char_start':2})['valid']
