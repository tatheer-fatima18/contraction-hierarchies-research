"""Directed weighted graphs used by the contraction algorithms.

Edge weights are positive integers so witness comparisons stay exact.
A shortcut remembers the contracted vertex that created it (`via`), which
lets a query unpack back to an original-graph path.
"""

from __future__ import annotations


class DiGraph:
    def __init__(self, n: int):
        if n < 0:
            raise ValueError("n must be non-negative")
        self.n = n
        self.out: list[dict[int, int]] = [dict() for _ in range(n)]
        self.inn: list[dict[int, int]] = [dict() for _ in range(n)]
        self.via: dict[tuple[int, int], int] = {}
        self.alive = [True] * n
        self.alive_count = n

    def add_edge(self, u: int, v: int, weight: int, via: int = -1) -> bool:
        """Insert u -> v, or replace it when `weight` is strictly smaller.

        Equal weights keep the edge already stored. Returns True when the
        graph changes.
        """
        if u == v:
            return False
        if weight <= 0:
            raise ValueError("edge weights must be positive")
        current = self.out[u].get(v)
        if current is not None and current <= weight:
            return False
        self.out[u][v] = weight
        self.inn[v][u] = weight
        self.via[(u, v)] = via
        return True

    def remove_edge(self, u: int, v: int) -> None:
        self.out[u].pop(v, None)
        self.inn[v].pop(u, None)
        self.via.pop((u, v), None)

    def remove_vertex(self, u: int) -> None:
        if not self.alive[u]:
            return
        for v in list(self.out[u]):
            self.inn[v].pop(u, None)
            self.via.pop((u, v), None)
        self.out[u].clear()
        for v in list(self.inn[u]):
            self.out[v].pop(u, None)
            self.via.pop((v, u), None)
        self.inn[u].clear()
        self.alive[u] = False
        self.alive_count -= 1

    def out_edges(self, u: int) -> list[tuple[int, int]]:
        return list(self.out[u].items())

    def in_edges(self, u: int) -> list[tuple[int, int]]:
        return list(self.inn[u].items())

    def neighbors(self, u: int) -> set[int]:
        return set(self.out[u]) | set(self.inn[u])

    def incident_count(self, u: int) -> int:
        """Directed edges touching u. A mutual pair counts as two edges."""
        return len(self.out[u]) + len(self.inn[u])

    def vertices(self) -> list[int]:
        return [i for i in range(self.n) if self.alive[i]]

    def edge_count(self) -> int:
        return sum(len(adj) for adj in self.out)

    def copy(self) -> DiGraph:
        other = DiGraph(self.n)
        other.alive = self.alive.copy()
        other.alive_count = self.alive_count
        other.via = dict(self.via)
        for u in range(self.n):
            other.out[u] = dict(self.out[u])
            other.inn[u] = dict(self.inn[u])
        return other
