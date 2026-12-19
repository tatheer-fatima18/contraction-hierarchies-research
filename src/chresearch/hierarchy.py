"""Contraction hierarchy query.

Section 5 of Wan et al.: a forward search follows edges toward higher rank
in their original direction, and a backward search follows edges toward
higher rank against their original direction. Both searches are Dijkstra
searches, and they stop once neither queue can improve the best meeting
distance.
"""

from __future__ import annotations

import heapq
from dataclasses import dataclass, field

from chresearch.search import INF, QueryResult


@dataclass
class BuildStats:
    method: str
    seconds: float
    witness_searches: int
    shortcuts_added: int
    edges_pruned: int
    rounds: int
    ch_edges: int
    theta: int | None
    levels: int = 0
    workers: int = 1


@dataclass
class ContractionHierarchy:
    n: int
    # up_fwd[u] = (higher neighbor, weight) for an original-direction edge u -> v
    up_fwd: list[list[tuple[int, int]]]
    # up_bwd[u] = (higher neighbor, weight) for an original-direction edge v -> u
    up_bwd: list[list[tuple[int, int]]]
    rank: list[int]
    edge_via: dict[tuple[int, int], int]
    stats: BuildStats
    order: list[int] = field(default_factory=list)

    def query(self, source: int, target: int) -> QueryResult:
        if source == target:
            return QueryResult(0, [source], 1, 0)
        dist_f = [INF] * self.n
        dist_b = [INF] * self.n
        parent_f = [-1] * self.n
        parent_b = [-1] * self.n
        dist_f[source] = 0
        dist_b[target] = 0
        pq_f: list[tuple[float, int]] = [(0, source)]
        pq_b: list[tuple[float, int]] = [(0, target)]
        settled_f = [False] * self.n
        settled_b = [False] * self.n
        best = INF
        meet = -1
        settled = 0

        while pq_f or pq_b:
            forward_key = pq_f[0][0] if pq_f else INF
            backward_key = pq_b[0][0] if pq_b else INF
            if forward_key >= best and backward_key >= best:
                break
            if forward_key <= backward_key:
                d, u = heapq.heappop(pq_f)
                if settled_f[u] or d != dist_f[u]:
                    continue
                if d >= best:
                    pq_f.clear()
                    continue
                settled_f[u] = True
                settled += 1
                if settled_b[u] and dist_f[u] + dist_b[u] < best:
                    best = dist_f[u] + dist_b[u]
                    meet = u
                for v, w in self.up_fwd[u]:
                    nd = d + w
                    if nd < dist_f[v]:
                        dist_f[v] = nd
                        parent_f[v] = u
                        heapq.heappush(pq_f, (nd, v))
            else:
                d, u = heapq.heappop(pq_b)
                if settled_b[u] or d != dist_b[u]:
                    continue
                if d >= best:
                    pq_b.clear()
                    continue
                settled_b[u] = True
                settled += 1
                if settled_f[u] and dist_f[u] + dist_b[u] < best:
                    best = dist_f[u] + dist_b[u]
                    meet = u
                for v, w in self.up_bwd[u]:
                    nd = d + w
                    if nd < dist_b[v]:
                        dist_b[v] = nd
                        parent_b[v] = u
                        heapq.heappush(pq_b, (nd, v))

        if best == INF or meet < 0:
            return QueryResult(INF, [], settled, 0)
        path, hops = self._unpack_path(source, target, meet, parent_f, parent_b)
        return QueryResult(best, path, settled, hops)

    def _unpack_path(
        self,
        source: int,
        target: int,
        meet: int,
        parent_f: list[int],
        parent_b: list[int],
    ) -> tuple[list[int], int]:
        forward: list[int] = [meet]
        node = meet
        while node != source:
            node = parent_f[node]
            if node < 0:
                return [], 0
            forward.append(node)
        forward.reverse()

        backward: list[int] = []
        node = meet
        while node != target:
            node = parent_b[node]
            if node < 0:
                return [], 0
            backward.append(node)

        ch_nodes = forward + backward
        hops = max(0, len(ch_nodes) - 1)
        if len(ch_nodes) == 1:
            return [source], hops
        unpacked: list[int] = []
        for a, b in zip(ch_nodes, ch_nodes[1:]):
            piece = self._unpack_edge(a, b)
            unpacked.extend(piece if not unpacked else piece[1:])
        return unpacked, hops

    def _unpack_edge(self, u: int, v: int, seen: set[tuple[int, int]] | None = None) -> list[int]:
        if seen is None:
            seen = set()
        if (u, v) in seen:
            return [u, v]
        seen.add((u, v))
        via = self.edge_via.get((u, v), -1)
        if via < 0 or via == u or via == v:
            return [u, v]
        left = self._unpack_edge(u, via, seen)
        right = self._unpack_edge(via, v, seen)
        return left[:-1] + right


def shortcut_needed(via: int, witnessed: float | None) -> bool:
    """Whether contracting a vertex must keep a shortcut of weight `via`.

    `witnessed` is a known upper bound on the true overlay distance, or None
    when the witness search did not settle the target (Algorithm 3 treats that
    case as infinity and always keeps the shortcut). Distances on the overlay
    never increase, so an older finite bound is still safe: a strictly longer
    candidate is redundant, and every other candidate is kept.
    """
    if witnessed is None or witnessed == INF:
        return True
    return via <= witnessed
