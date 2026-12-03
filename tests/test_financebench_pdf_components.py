from scripts.evaluate_financebench_pdf_components import aggregate, candidate_indices, metrics


def test_chunk_metrics_include_misses_and_unique_gold():
    m = metrics(['a', 'x', 'b'], ['a', 'b', 'c', 'c'])
    assert m == {'gold_chunks': 3, 'recall_at_5': 2/3, 'recall_at_10': 2/3, 'hit_at_10': True, 'mrr_at_10': 1.0}
    assert metrics(['x'], []) is None
    assert metrics(['x'], ['a'])['mrr_at_10'] == 0


def test_aggregate_excludes_unscorable():
    m = metrics(['a'], ['a'])
    assert aggregate([{'metrics': m}, {'metrics': None}])['n'] == 1
    assert aggregate([{'metrics': None}]) == {'n': 0}


def test_candidates_include_all_boundary_ties():
    scores = [9, 8, 7, 7, 7, 1]
    assert candidate_indices(scores, 3) == [0, 1, 2, 3, 4]
    assert candidate_indices([0, 0], 10) == [0, 1]
    assert candidate_indices([], 10) == []


def test_optimized_order_matches_full_dense_then_lexical_order():
    from src.retrieval.lexical import rank_order
    import random
    rng = random.Random(510)
    for size in (1, 9, 10, 30, 100):
        for _ in range(30):
            scores = [rng.randrange(5) for _ in range(size)]
            dense_scores = [rng.random() for _ in range(size)]
            dense = sorted(range(size), key=lambda i: (-dense_scores[i], i))
            full = [dense[i] for i in rank_order([scores[j] for j in dense])][:10]
            optimized = sorted(candidate_indices(scores), key=lambda i: (-scores[i], -dense_scores[i], i))[:10]
            assert optimized == full
