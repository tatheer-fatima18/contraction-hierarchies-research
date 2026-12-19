"""Graphs in the same families as the paper's benchmark, at laptop scale.

Wan et al. evaluate road networks, low-degree meshes, chains, and k-NN graphs
with millions of vertices. These generators keep the structure — grid roads,
directed chains, and k nearest neighbors — and the size small enough for a
pure Python witness search.
"""

from __future__ import annotations

import random

from chresearch.graph import DiGraph


def grid_road(width: int, height: int | None = None, seed: int = 0) -> DiGraph:
    """Four-connected grid with varied positive travel costs in both directions."""
    height = width if height is None else height
    graph = DiGraph(width * height)
    rng = random.Random(seed)

    def index(x: int, y: int) -> int:
        return y * width + x

    for y in range(height):
        for x in range(width):
            here = index(x, y)
            if x + 1 < width:
                weight = 1 + rng.randrange(5)
                other = index(x + 1, y)
                graph.add_edge(here, other, weight)
                graph.add_edge(other, here, weight)
            if y + 1 < height:
                weight = 1 + rng.randrange(5)
                other = index(x, y + 1)
                graph.add_edge(here, other, weight)
                graph.add_edge(other, here, weight)
    return graph


def directed_chain(n: int, seed: int = 0) -> DiGraph:
    """A directed path. Contracting an interior vertex adds one shortcut."""
    graph = DiGraph(n)
    rng = random.Random(seed)
    for vertex in range(n - 1):
        graph.add_edge(vertex, vertex + 1, 1 + rng.randrange(32))
    return graph


def knn_graph(n: int, k: int, seed: int = 0) -> DiGraph:
    """Directed k-NN graph on random points in the unit square.

    Weights are Euclidean distance scaled to positive integers, matching the
    paper's use of k-NN graphs to vary average degree.
    """
    if k >= n:
        raise ValueError("k must be smaller than n")
    rng = random.Random(seed)
    points = [(rng.random(), rng.random()) for _ in range(n)]
    graph = DiGraph(n)
    for source, (x, y) in enumerate(points):
        ranked = []
        for target, (px, py) in enumerate(points):
            if target == source:
                continue
            ranked.append((((x - px) ** 2 + (y - py) ** 2), target, px, py))
        ranked.sort()
        for _dist2, target, px, py in ranked[:k]:
            weight = max(1, round((((x - px) ** 2 + (y - py) ** 2) ** 0.5) * 1000))
            graph.add_edge(source, target, weight)
    return graph


def example_graph() -> DiGraph:
    """Five-vertex graph used in the README and the unit tests.

    Shortest path from 0 to 4 is 0 -> 2 -> 1 -> 3 -> 4 with distance 10.
    """
    graph = DiGraph(5)
    edges = [
        (0, 1, 4),
        (0, 2, 2),
        (1, 3, 5),
        (2, 1, 1),
        (2, 4, 10),
        (3, 4, 2),
    ]
    for u, v, w in edges:
        graph.add_edge(u, v, w)
    return graph
