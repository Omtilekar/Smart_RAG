from scripts.evaluate_financebench_production import classify, resolve_cik


def row(**changes):
    value = {'doc_type': '10k', 'doc_period': '2019', 'company': 'Acme',
             'doc_link': 'https://example.test/CIK-0000000123/filing.pdf',
             'evidence': [{'evidence_text': 'A verified evidence passage.'}]}
    value.update(changes)
    return value


def test_scope_exclusions_and_unresolved_identity(tmp_path):
    assert classify(row(doc_type='10q'), [], lambda _: set(), tmp_path)['status'] == 'unsupported_form'
    assert classify(row(doc_period='2022'), [], lambda _: set(), tmp_path)['status'] == 'outside_corpus_year'
    assert classify(row(doc_link='https://example.test/a', company='X'), [], lambda _: set(), tmp_path)['status'] == 'identity_unresolved'
    assert classify(row(), [], lambda _: set(), tmp_path)['status'] == 'no_same_label_filing'


def test_scope_candidate_and_evidence_alignment(tmp_path):
    (tmp_path / '123_2019.md').write_text('A VERIFIED  evidence passage. Other text.', encoding='utf-8')
    result = classify(row(), [], lambda _: set(), tmp_path)
    assert result['status'] == 'candidate_scope_unverified'
    assert result['full_reference_evidence_aligned'] == 1
    assert result['cik'] == 123


def test_ambiguous_names_never_guessed():
    item = row(doc_link='https://example.test/a')
    assert resolve_cik(item, [(1, 'ACME INC'), (2, 'ACME CORP')], lambda _: set())[0] is None
    assert resolve_cik(item, [(1, 'ACME INC')], lambda _: set())[0] == 1
