from scripts.build_split_word_probe import probe_for_document


def offsets(text):
    return [(i,i+1) for i,c in enumerate(text) if not c.isspace()]


def test_finds_unique_split_word_and_verifiable_offsets():
    text=('x '*254)+'dividends later'
    p=probe_for_document(text,offsets(text))
    assert p['word']=='dividends'
    assert text[p['char_start']:p['char_end']]==p['word']
    assert p['char_start']<p['original_cut']<p['char_end']


def test_repeated_or_uppercase_words_not_selected():
    assert probe_for_document(('x '*254)+'dividends dividends', offsets(('x '*254)+'dividends dividends')) is None
    assert probe_for_document(('x '*254)+'DIVIDENDS later', offsets(('x '*254)+'DIVIDENDS later')) is None


def test_probe_scores_word_and_context_separately():
    from scripts.evaluate_split_word_probe import score_ranked
    ranked=[{'char_start':0,'char_end':10},{'char_start':8,'char_end':16}]
    assert score_ranked(ranked,9,12,5,15)=={'word_rank':2,'context_half_rank':1,'context_full_rank':None}
    assert score_ranked([],9,12,5,15)=={'word_rank':None,'context_half_rank':None,'context_full_rank':None}
