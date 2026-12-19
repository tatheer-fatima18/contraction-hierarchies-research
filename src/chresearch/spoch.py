"""SPoCH construction, following Algorithms 2–6 of Wan et al. (ICS 2025).

The C++ system contracts an independent set with fork-join parallelism and
a phase-concurrent hash table. This module keeps that contraction schedule
and the three LocalSearch techniques that also cut sequential work:

- batching: one witness search per source, covering every affected target
- memoization: reuse a distance that is still a valid upper bound
- pruning: drop an overlay edge that is strictly longer than a known path

The expensive work in each round is the witness search. With `workers=1`
those searches run in this process. With `workers>1` the sources are split
across a process pool from the standard library. Shortcut insertion stays
in the parent process, so two workers cannot write the same overlay edge.
"""

from __future__ import annotations

import time
from concurrent.futures import ProcessPoolExecutor

from chresearch.graph import DiGraph
from chresearch.hierarchy import INF, BuildStats, ContractionHierarchy, shortcut_needed
from chresearch.search import WitnessSearch


def _select(graph: DiGraph, score: dict[int, int]) -> list[int]:
    """Vertices that are strictly minimum in their neighborhood (Algorithm 5).

    Ties break toward the smaller vertex id, which is the paper's label order.
    The global minimum of (score, id) is always selected, so a non-empty
    overlay always yields a non-empty independent set.
    """
    chosen: list[int] = []
    for vertex in graph.vertices():
        key = (score[vertex], vertex)
        if all(key < (score[neighbor], neighbor) for neighbor in graph.neighbors(vertex)):
            chosen.append(vertex)
    return chosen


def build_spoch(graph: DiGraph, theta: int | None = None, workers: int = 1) -> ContractionHierarchy:
    """Build a contraction hierarchy by Algorithms 2–6.

    `workers` is the size of the process pool used for witness searches.
    One worker keeps the search in this process and avoids pool startup.
    """
    if workers < 1:
        raise ValueError("workers must be at least 1")
    started = time.perf_counter()
    overlay = graph.copy()
    search = WitnessSearch(graph.n)
    up_fwd: list[list[tuple[int, int]]] = [[] for _ in range(graph.n)]
    up_bwd: list[list[tuple[int, int]]] = [[] for _ in range(graph.n)]
    edge_via: dict[tuple[int, int], int] = {}
    score = {vertex: 0 for vertex in range(graph.n)}
    # (tail, head) -> upper bound on the overlay distance
    memo: dict[tuple[int, int], float] = {}
    affected = set(overlay.vertices())
    sources = set(affected)
    level_of = [-1] * graph.n
    score_at_contraction = [0] * graph.n
    witness_searches = 0
    shortcuts_added = 0
    edges_pruned = 0
    rounds = 0
    pool: ProcessPoolExecutor | None = None

    try:
        if workers > 1:
            pool = ProcessPoolExecutor(max_workers=workers)
        while overlay.alive_count:
            rounds += 1
            if rounds > graph.n + 1:
                raise RuntimeError("SPoCH did not contract a vertex")
            witness_searches += _local_search(
                overlay, sources, affected, memo, search, theta, pool, workers
            )
            edges_pruned += _prune(overlay, sources, memo)
            _rescore(overlay, affected, memo, score)
            chosen = _select(overlay, score)
            if not chosen:
                chosen = [min(overlay.vertices(), key=lambda vertex: (score[vertex], vertex))]
            added, sources, affected = _contract(
                overlay,
                chosen,
                memo,
                score,
                up_fwd,
                up_bwd,
                edge_via,
                level_of,
                score_at_contraction,
                rounds - 1,
            )
            shortcuts_added += added
    finally:
        if pool is not None:
            pool.shutdown()

    order = sorted(
        range(graph.n),
        key=lambda vertex: (level_of[vertex], score_at_contraction[vertex], vertex),
    )
    rank = [0] * graph.n
    for position, vertex in enumerate(order):
        rank[vertex] = position
    stats = BuildStats(
        method="spoch",
        seconds=time.perf_counter() - started,
        witness_searches=witness_searches,
        shortcuts_added=shortcuts_added,
        edges_pruned=edges_pruned,
        rounds=rounds,
        ch_edges=sum(len(edges) for edges in up_fwd) + sum(len(edges) for edges in up_bwd),
        theta=theta,
        levels=rounds,
        workers=workers,
    )
    return ContractionHierarchy(graph.n, up_fwd, up_bwd, rank, edge_via, stats, order)


def _witness_jobs(
    graph: DiGraph,
    sources: set[int],
    affected: set[int],
    memo: dict[tuple[int, int], float],
) -> list[tuple[int, tuple[int, ...]]]:
    """Sources that still need a witness search, and the targets of each search."""
    jobs: list[tuple[int, tuple[int, ...]]] = []
    for source in sources:
        if not graph.alive[source]:
            continue
        targets: set[int] = set()
        for hop, _weight in graph.out_edges(source):
            if hop not in affected:
                continue
            for target in graph.out[hop]:
                if target == source:
                    continue
                known = memo.get((source, target))
                if known is not None and known < INF:
                    continue
                targets.add(target)
        if targets:
            jobs.append((source, tuple(sorted(targets))))
    jobs.sort()
    return jobs


def _apply_search(
    memo: dict[tuple[int, int], float],
    source: int,
    targets: tuple[int, ...],
    found: dict[int, float],
) -> None:
    for target in targets:
        memo[(source, target)] = found.get(target, INF)


def _split_jobs(
    jobs: list[tuple[int, tuple[int, ...]]], workers: int
) -> list[list[tuple[int, tuple[int, ...]]]]:
    workers = min(workers, len(jobs))
    chunks: list[list[tuple[int, tuple[int, ...]]]] = [[] for _ in range(workers)]
    for index, job in enumerate(jobs):
        chunks[index % workers].append(job)
    return [chunk for chunk in chunks if chunk]


def _search_chunk(
    payload: tuple[DiGraph, list[tuple[int, tuple[int, ...]]], int | None],
) -> tuple[list[tuple[int, int, float]], int]:
    """Run one worker's witness searches. Must stay importable for process spawn."""
    graph, jobs, theta = payload
    search = WitnessSearch(graph.n)
    updates: list[tuple[int, int, float]] = []
    for source, targets in jobs:
        found, _settled = search.distances(graph, source, set(targets), theta)
        for target in targets:
            updates.append((source, target, found.get(target, INF)))
    return updates, len(jobs)


def _local_search(
    graph: DiGraph,
    sources: set[int],
    affected: set[int],
    memo: dict[tuple[int, int], float],
    search: WitnessSearch,
    theta: int | None,
    pool: ProcessPoolExecutor | None,
    workers: int,
) -> int:
    """Algorithm 3. Returns the number of witness searches."""
    jobs = _witness_jobs(graph, sources, affected, memo)
    if not jobs:
        return 0
    if pool is None or workers == 1 or len(jobs) == 1:
        for source, targets in jobs:
            found, _settled = search.distances(graph, source, set(targets), theta)
            _apply_search(memo, source, targets, found)
        return len(jobs)

    searches = 0
    payloads = [(graph, chunk, theta) for chunk in _split_jobs(jobs, workers)]
    for updates, used in pool.map(_search_chunk, payloads):
        searches += used
        for source, target, distance in updates:
            memo[(source, target)] = distance
    return searches


def _prune(graph: DiGraph, sources: set[int], memo: dict[tuple[int, int], float]) -> int:
    """Delete overlay edges strictly longer than a memoized upper bound."""
    removed = 0
    for source in list(sources):
        if not graph.alive[source]:
            continue
        for target, weight in graph.out_edges(source):
            bound = memo.get((source, target))
            if bound is not None and bound < INF and weight > bound:
                graph.remove_edge(source, target)
                removed += 1
    return removed


def _rescore(
    graph: DiGraph,
    affected: set[int],
    memo: dict[tuple[int, int], float],
    score: dict[int, int],
) -> None:
    """Algorithm 4: edge difference from memoized witness distances."""
    for vertex in affected:
        if not graph.alive[vertex]:
            continue
        shortcuts = 0
        for tail, in_weight in graph.in_edges(vertex):
            for head, out_weight in graph.out_edges(vertex):
                if tail == head:
                    continue
                if shortcut_needed(in_weight + out_weight, memo.get((tail, head))):
                    shortcuts += 1
        score[vertex] = shortcuts - graph.incident_count(vertex)


def _contract(
    graph: DiGraph,
    chosen: list[int],
    memo: dict[tuple[int, int], float],
    score: dict[int, int],
    up_fwd: list[list[tuple[int, int]]],
    up_bwd: list[list[tuple[int, int]]],
    edge_via: dict[tuple[int, int], int],
    level_of: list[int],
    score_at_contraction: list[int],
    level: int,
) -> tuple[int, set[int], set[int]]:
    """Algorithm 6.

    Returns shortcuts inserted, the next witness-source set VW, and the
    surviving neighbors VA whose scores must be recomputed.
    """
    chosen_set = set(chosen)
    snapshots: list[tuple[int, list[tuple[int, int]], list[tuple[int, int]]]] = []
    for vertex in chosen:
        snapshots.append((vertex, graph.in_edges(vertex), graph.out_edges(vertex)))

    shortcut_sources: set[int] = set()
    pending: list[tuple[int, int, int, int]] = []
    for vertex, incoming, outgoing in snapshots:
        level_of[vertex] = level
        score_at_contraction[vertex] = score[vertex]
        for tail, weight in incoming:
            up_bwd[vertex].append((tail, weight))
            edge_via[(tail, vertex)] = graph.via.get((tail, vertex), -1)
        for head, weight in outgoing:
            up_fwd[vertex].append((head, weight))
            edge_via[(vertex, head)] = graph.via.get((vertex, head), -1)
        for tail, in_weight in incoming:
            for head, out_weight in outgoing:
                if tail == head:
                    continue
                via = in_weight + out_weight
                if shortcut_needed(via, memo.get((tail, head))):
                    shortcut_sources.add(tail)
                    pending.append((tail, head, via, vertex))

    for vertex, _incoming, _outgoing in snapshots:
        graph.remove_vertex(vertex)

    inserted = 0
    for tail, head, via, midpoint in pending:
        if graph.alive[tail] and graph.alive[head] and graph.add_edge(tail, head, via, via=midpoint):
            inserted += 1

    next_sources = {vertex for vertex in shortcut_sources if graph.alive[vertex]}
    for vertex in list(next_sources):
        for tail in graph.inn[vertex]:
            if graph.alive[tail]:
                next_sources.add(tail)
    affected: set[int] = set()
    for vertex, incoming, outgoing in snapshots:
        for tail, _weight in incoming:
            if tail not in chosen_set and graph.alive[tail]:
                affected.add(tail)
        for head, _weight in outgoing:
            if head not in chosen_set and graph.alive[head]:
                affected.add(head)
    return inserted, next_sources, affected
