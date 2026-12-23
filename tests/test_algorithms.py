"""Correctness checks against Dijkstra on the original graph."""

from __future__ import annotations

import random
import time

import pytest

from chresearch import experiment
from chresearch.classical import build_classical
from chresearch.generate import directed_chain, example_graph, grid_road, knn_graph
from chresearch.graph import DiGraph
from chresearch.search import INF, dijkstra
from chresearch.spoch import build_spoch
from chresearch.stress import run as run_stress


def _path_weight(graph: DiGraph, path: list[int]) -> float:
    if len(path) < 2:
        return 0
    total = 0
    for u, v in zip(path, path[1:]):
        weight = graph.out[u].get(v)
        if weight is None:
            return INF
        total += weight
    return total


def _assert_matches(graph: DiGraph, queries: list[tuple[int, int]], theta: int | None) -> None:
    hierarchies = [
        build_classical(graph, theta=theta),
        build_spoch(graph, theta=theta),
        build_spoch(graph, theta=theta, workers=2),
    ]
    for source, target in queries:
        distances, _parent, _settled = dijkstra(graph, source)
        expected = distances[target]
        for hierarchy in hierarchies:
            result = hierarchy.query(source, target)
            if expected == INF:
                assert result.distance == INF
                assert result.path == []
                continue
            assert result.distance == expected
            assert result.path[0] == source and result.path[-1] == target
            assert _path_weight(graph, result.path) == expected


def test_example_path_is_the_one_in_the_readme():
    graph = example_graph()
    result = build_spoch(graph).query(0, 4)
    assert result.distance == 10
    assert result.path == [0, 2, 1, 3, 4]


def test_same_vertex_and_unreachable():
    graph = example_graph()
    for build in (build_classical, build_spoch):
        hierarchy = build(graph)
        assert hierarchy.query(3, 3).path == [3]
        assert hierarchy.query(4, 0).distance == INF


def test_chain_adds_the_bypass():
    graph = directed_chain(6, seed=1)
    hierarchy = build_classical(graph)
    distances, _parent, _settled = dijkstra(graph, 0)
    result = hierarchy.query(0, 5)
    assert result.distance == distances[5]
    assert result.path == [0, 1, 2, 3, 4, 5]


@pytest.mark.parametrize("theta", [None, 1, 4])
def test_grid_distances_survive_a_short_witness_limit(theta):
    graph = grid_road(6, seed=2)
    queries = [(0, graph.n - 1), (3, 20), (8, 8), (14, 2)]
    _assert_matches(graph, queries, theta)


def test_random_queries_on_knn_and_chain():
    rng = random.Random(7)
    graphs = [knn_graph(25, 3, seed=3), directed_chain(18, seed=4), grid_road(5, seed=5)]
    for graph in graphs:
        queries = [(rng.randrange(graph.n), rng.randrange(graph.n)) for _ in range(12)]
        _assert_matches(graph, queries, theta=None)


def test_spoch_uses_fewer_witness_searches_than_pairwise_contraction():
    graph = grid_road(8, seed=1)
    classical = build_classical(graph)
    spoch = build_spoch(graph)
    assert spoch.stats.witness_searches < classical.stats.witness_searches
    assert spoch.stats.rounds < graph.n


def test_parallel_spoch_matches_sequential_distances_and_search_count():
    graph = grid_road(8, seed=1)
    sequential = build_spoch(graph, workers=1)
    parallel = build_spoch(graph, workers=2)
    assert parallel.stats.workers == 2
    assert parallel.stats.witness_searches == sequential.stats.witness_searches
    queries = [(0, graph.n - 1), (3, 20), (8, 40), (14, 2)]
    for source, target in queries:
        left = sequential.query(source, target)
        right = parallel.query(source, target)
        assert left.distance == right.distance
        distances, _parent, _settled = dijkstra(graph, source)
        assert right.distance == distances[target]


def test_workers_must_be_positive():
    graph = example_graph()
    with pytest.raises(ValueError):
        build_spoch(graph, workers=0)


def test_all_pairs_match_dijkstra():
    checked, mismatches = run_stress(seeds=1)
    assert checked > 0
    assert mismatches == 0


def test_query_time_excludes_the_dijkstra_check(monkeypatch):
    graph = example_graph()
    original = experiment.dijkstra_to

    def slow_dijkstra(*args):
        time.sleep(0.005)
        return original(*args)

    monkeypatch.setattr(experiment, "dijkstra_to", slow_dijkstra)
    _bad, _settled, query_us, _base_settled, base_us = experiment._evaluate(
        graph, build_spoch(graph), [(0, 4), (0, 3)]
    )
    assert base_us >= 5000
    assert query_us < base_us / 2
