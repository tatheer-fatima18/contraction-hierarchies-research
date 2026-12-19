"""Dijkstra searches used as the baseline and as witness-path searches.

Witness searches follow Algorithms 1 and 3 of Wan et al. (ICS 2025): Dijkstra
from a source that stops once every requested target is settled, or once
`max_settled` vertices have been settled. A target that is not settled is
treated as unreachable for that search, which forces a shortcut.
"""

from __future__ import annotations

import heapq
import math
from dataclasses import dataclass

from chresearch.graph import DiGraph

INF = math.inf


class WitnessSearch:
    """Reusable Dijkstra with generation stamps, to avoid reallocating arrays."""

    def __init__(self, n: int):
        self.n = n
        self.dist = [0] * n
        self.seen = [0] * n
        self.settled = [0] * n
        self.generation = 0

    def distances(
        self,
        graph: DiGraph,
        source: int,
        targets: set[int],
        max_settled: int | None,
    ) -> tuple[dict[int, float], int]:
        """Shortest distances from `source` to the targets that get settled.

        Returns (found, settled_count). Targets absent from `found` were not
        settled before the limit and must be treated as infinite.
        """
        if not targets:
            return {}, 0
        self.generation += 1
        gen = self.generation
        dist = self.dist
        seen = self.seen
        settled = self.settled
        dist[source] = 0
        seen[source] = gen
        heap: list[tuple[float, int]] = [(0, source)]
        remaining = set(targets)
        found: dict[int, float] = {}
        settled_count = 0
        if source in remaining:
            found[source] = 0
            remaining.remove(source)
        while heap and remaining:
            d, u = heapq.heappop(heap)
            if seen[u] != gen or d != dist[u] or settled[u] == gen:
                continue
            settled[u] = gen
            settled_count += 1
            if u in remaining:
                found[u] = d
                remaining.remove(u)
                if not remaining:
                    break
            if max_settled is not None and settled_count >= max_settled:
                break
            for v, w in graph.out[u].items():
                nd = d + w
                if seen[v] != gen or nd < dist[v]:
                    dist[v] = nd
                    seen[v] = gen
                    heapq.heappush(heap, (nd, v))
        return found, settled_count


def dijkstra(graph: DiGraph, source: int) -> tuple[list[float], list[int], int]:
    """Full single-source distances on the original graph.

    Returns (dist, parent, settled_count). Unreachable vertices stay at infinity
    and their parent is -1.
    """
    n = graph.n
    dist = [INF] * n
    parent = [-1] * n
    dist[source] = 0
    heap: list[tuple[float, int]] = [(0, source)]
    settled_count = 0
    done = [False] * n
    while heap:
        d, u = heapq.heappop(heap)
        if done[u] or d != dist[u]:
            continue
        done[u] = True
        settled_count += 1
        for v, w in graph.out[u].items():
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                parent[v] = u
                heapq.heappush(heap, (nd, v))
    return dist, parent, settled_count


def dijkstra_to(graph: DiGraph, source: int, target: int) -> tuple[float, int]:
    """Point-to-point Dijkstra that stops when `target` is settled.

    The settled count is the work of one s-t query, which is the baseline
    a contraction-hierarchy query has to beat. Unreachable targets return
    (infinity, settled_count).
    """
    if source == target:
        return 0, 1
    dist = [INF] * graph.n
    dist[source] = 0
    heap: list[tuple[float, int]] = [(0, source)]
    done = [False] * graph.n
    settled_count = 0
    while heap:
        d, u = heapq.heappop(heap)
        if done[u] or d != dist[u]:
            continue
        done[u] = True
        settled_count += 1
        if u == target:
            return d, settled_count
        for v, w in graph.out[u].items():
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                heapq.heappush(heap, (nd, v))
    return INF, settled_count


@dataclass
class QueryResult:
    distance: float
    path: list[int]
    settled: int
    ch_hops: int
