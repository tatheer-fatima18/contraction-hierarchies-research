"""Measure how vertex numbering changes SPoCH on chain graphs.

Run with `PYTHONPATH=src python3 -m chresearch.chains`.

Every vertex of a chain starts with the same score, and SPoCH breaks ties
toward the smaller vertex number. When the chain is numbered from one end to
the other, only one vertex wins in each round. Shuffling the numbers keeps the
same chain but lets many vertices win at once.
"""

from __future__ import annotations

import csv
import random
import statistics

from chresearch.classical import build_classical
from chresearch.experiment import TABLES
from chresearch.generate import directed_chain
from chresearch.graph import DiGraph
from chresearch.search import dijkstra
from chresearch.spoch import build_spoch

LENGTHS = (40, 80, 160)
REPEATS = 15


def shuffled(graph: DiGraph, seed: int) -> DiGraph:
    """The same graph with its vertices renumbered at random."""
    label = list(range(graph.n))
    random.Random(seed).shuffle(label)
    result = DiGraph(graph.n)
    for tail in range(graph.n):
        for head, weight in graph.out_edges(tail):
            result.add_edge(label[tail], label[head], weight)
    return result


def measure(graph: DiGraph, length: int, numbering: str) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    truth = [dijkstra(graph, source)[0] for source in range(graph.n)]
    for method, build in (("classical", build_classical), ("spoch", build_spoch)):
        builds = [build(graph) for _ in range(REPEATS)]
        hierarchy = builds[0]
        rows.append(
            {
                "length": length,
                "numbering": numbering,
                "method": method,
                "rounds": hierarchy.stats.rounds,
                "witness_searches": hierarchy.stats.witness_searches,
                "shortcuts": hierarchy.stats.shortcuts_added,
                "build_ms": 1000 * statistics.median(item.stats.seconds for item in builds),
                "mismatches": sum(
                    hierarchy.query(source, target).distance != truth[source][target]
                    for source in range(graph.n)
                    for target in range(graph.n)
                ),
            }
        )
    return rows


def main() -> None:
    rows: list[dict[str, object]] = []
    for length in LENGTHS:
        chain = directed_chain(length, seed=3)
        rows.extend(measure(chain, length, "in order"))
        rows.extend(measure(shuffled(chain, seed=1), length, "shuffled"))
    path = TABLES / "chains.csv"
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for row in rows:
        print("  ".join(f"{key} {value:.2f}" if isinstance(value, float) else f"{key} {value}" for key, value in row.items()))
    print(f"Wrote {path}")


if __name__ == "__main__":
    main()
