"""Classical contraction hierarchies (Geisberger et al., as Algorithm 1).

Vertices are contracted one at a time, lowest edge difference first.
Edge difference is the number of shortcuts a contraction would add, minus
the number of incident edges. Each candidate pair runs its own witness-path
search. That separate search is the work SPoCH batches.
"""

from __future__ import annotations

import heapq
import time

from chresearch.graph import DiGraph
from chresearch.hierarchy import BuildStats, ContractionHierarchy, shortcut_needed
from chresearch.search import WitnessSearch


def _pairs(
    graph: DiGraph,
    vertex: int,
    search: WitnessSearch,
    theta: int | None,
) -> tuple[list[tuple[int, int, int]], int]:
    """Shortcuts required to contract `vertex`, and one witness search per pair.

    Algorithm 1 runs a separate witness-path search for every in/out pair.
    Batching those searches is the step SPoCH adds, so the classical count
    stays at one search per pair.
    """
    shortcuts: list[tuple[int, int, int]] = []
    searches = 0
    incoming = graph.in_edges(vertex)
    outgoing = graph.out_edges(vertex)
    for tail, in_weight in incoming:
        for head, out_weight in outgoing:
            if tail == head:
                continue
            found, _ = search.distances(graph, tail, {head}, theta)
            searches += 1
            via = in_weight + out_weight
            if shortcut_needed(via, found.get(head)):
                shortcuts.append((tail, head, via))
    return shortcuts, searches


def _edge_difference(graph: DiGraph, vertex: int, shortcuts: list[tuple[int, int, int]]) -> int:
    return len(shortcuts) - graph.incident_count(vertex)


def build_classical(graph: DiGraph, theta: int | None = None) -> ContractionHierarchy:
    """Build a contraction hierarchy by Algorithm 1.

    `theta` limits how many vertices each witness search may settle. None
    searches until the target is settled. A limited search can add extra
    shortcuts; it does not change shortest-path distances.
    """
    started = time.perf_counter()
    overlay = graph.copy()
    search = WitnessSearch(graph.n)
    up_fwd: list[list[tuple[int, int]]] = [[] for _ in range(graph.n)]
    up_bwd: list[list[tuple[int, int]]] = [[] for _ in range(graph.n)]
    edge_via: dict[tuple[int, int], int] = {}
    score: dict[int, int] = {}
    witness_searches = 0
    shortcuts_added = 0

    def rescore(vertex: int) -> None:
        nonlocal witness_searches
        pairs, used = _pairs(overlay, vertex, search, theta)
        witness_searches += used
        score[vertex] = _edge_difference(overlay, vertex, pairs)

    for vertex in overlay.vertices():
        rescore(vertex)

    heap = [(score[v], v) for v in score]
    heapq.heapify(heap)
    order: list[int] = []
    contracted = [False] * graph.n

    while overlay.alive_count:
        vertex = -1
        while heap:
            value, candidate = heapq.heappop(heap)
            if contracted[candidate] or not overlay.alive[candidate]:
                continue
            if value != score.get(candidate):
                continue
            vertex = candidate
            break
        if vertex < 0:
            raise RuntimeError("classical contraction lost a vertex")

        # Lines 5–10 of Algorithm 1 rerun the witness searches on the current
        # overlay. The score that selected this vertex may be from an earlier
        # simulated contraction, and the graph may have changed since then.
        pairs, used = _pairs(overlay, vertex, search, theta)
        witness_searches += used
        neighbors = overlay.neighbors(vertex)
        for tail, weight in overlay.in_edges(vertex):
            up_bwd[vertex].append((tail, weight))
            edge_via[(tail, vertex)] = overlay.via.get((tail, vertex), -1)
        for head, weight in overlay.out_edges(vertex):
            up_fwd[vertex].append((head, weight))
            edge_via[(vertex, head)] = overlay.via.get((vertex, head), -1)

        for tail, head, via in pairs:
            if overlay.add_edge(tail, head, via, via=vertex):
                shortcuts_added += 1
        overlay.remove_vertex(vertex)
        contracted[vertex] = True
        order.append(vertex)

        for neighbor in neighbors:
            if overlay.alive[neighbor]:
                rescore(neighbor)
                heapq.heappush(heap, (score[neighbor], neighbor))

    rank = [0] * graph.n
    for position, vertex in enumerate(order):
        rank[vertex] = position
    stats = BuildStats(
        method="classical",
        seconds=time.perf_counter() - started,
        witness_searches=witness_searches,
        shortcuts_added=shortcuts_added,
        edges_pruned=0,
        rounds=len(order),
        ch_edges=sum(len(edges) for edges in up_fwd) + sum(len(edges) for edges in up_bwd),
        theta=theta,
        levels=len(order),
    )
    return ContractionHierarchy(graph.n, up_fwd, up_bwd, rank, edge_via, stats, order)
