from scripts.diagnose_financebench_pdf_misses import evidence_characterization


def test_characterizes_full_excerpt_and_page_fallback():
    pages = {'pages': [{'doc_name': 'fixture', 'page_number': 0, 'text': 'first second third', 'tables': []}]}
    chunks = [{'chunk_id': 'a', 'page_number': 0, 'text': 'first second'},
              {'chunk_id': 'b', 'page_number': 0, 'text': 'third'}]
    row = {'evidence': [{'evidence_page_num': 0, 'evidence_text': 'first second'},
                        {'evidence_page_num': 0, 'evidence_text': 'second third'}]}
    found = evidence_characterization(row, pages, chunks)
    assert [x['mapping'] for x in found] == ['exact_whole_excerpt_in_chunk', 'page_fallback']
