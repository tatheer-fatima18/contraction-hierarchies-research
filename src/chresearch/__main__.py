"""Show one hierarchy query on the small example graph."""

from __future__ import annotations

from chresearch.classical import build_classical
from chresearch.generate import example_graph
from chresearch.search import dijkstra
from chresearch.spoch import build_spoch


def main() -> None:
    graph = example_graph()
    source, target = 0, 4
    distances, _parent, settled = dijkstra(graph, source)
    classical = build_classical(graph)
    spoch = build_spoch(graph)
    parallel = build_spoch(graph, workers=2)
    classical_query = classical.query(source, target)
    spoch_query = spoch.query(source, target)
    parallel_query = parallel.query(source, target)
    print("Example road: vertices 0..4, query 0 -> 4")
    print(f"Dijkstra distance {distances[target]:.0f} after settling {settled} vertices")
    print(
        f"Classical CH distance {classical_query.distance:.0f}, "
        f"path {classical_query.path}, settled {classical_query.settled}, "
        f"build witness searches {classical.stats.witness_searches}"
    )
    print(
        f"SPoCH distance {spoch_query.distance:.0f}, "
        f"path {spoch_query.path}, settled {spoch_query.settled}, "
        f"build witness searches {spoch.stats.witness_searches}, "
        f"rounds {spoch.stats.rounds}"
    )
    print(
        f"SPoCH with 2 workers distance {parallel_query.distance:.0f}, "
        f"path {parallel_query.path}, settled {parallel_query.settled}"
    )


if __name__ == "__main__":
    main()
