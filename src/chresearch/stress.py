"""All-pairs correctness check of both hierarchies against Dijkstra.

Run with `python3 -m chresearch.stress`. It covers 36 generated graphs and
three witness-search limits, and exits with an error on any mismatch.
"""

from __future__ import annotations

from chresearch.classical import build_classical
from chresearch.generate import directed_chain, grid_road, knn_graph
from chresearch.search import dijkstra
from chresearch.spoch import build_spoch

SEEDS = 12
LIMITS = (None, 1, 3)


def run(seeds: int = SEEDS) -> tuple[int, int]:
    """Return (queries checked, mismatches)."""
    checked = 0
    mismatches = 0
    for seed in range(seeds):
        for graph in (grid_road(7, seed=seed), knn_graph(40, 3, seed=seed), directed_chain(20, seed=seed)):
            truth = [dijkstra(graph, source)[0] for source in range(graph.n)]
            for theta in LIMITS:
                for hierarchy in (build_classical(graph, theta=theta), build_spoch(graph, theta=theta)):
                    for source in range(graph.n):
                        for target in range(graph.n):
                            checked += 1
                            if hierarchy.query(source, target).distance != truth[source][target]:
                                mismatches += 1
    return checked, mismatches


def main() -> None:
    checked, mismatches = run()
    print(f"checked {checked} queries, mismatches {mismatches}")
    if mismatches:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
