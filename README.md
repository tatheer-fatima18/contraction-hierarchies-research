# Contraction hierarchies, sequential and parallel

A Python research project on [Parallel Contraction Hierarchies Can Be Efficient and Scalable](https://doi.org/10.1145/3721145.3725744) (Wan, Dong, Wang, Zhu, Gu, and Sun, ICS 2025).

Contraction hierarchies preprocess a road network so later shortest-path queries walk only upward. Building that hierarchy is the expensive step. SPoCH speeds it up by contracting many vertices at once. Only an independent set can be contracted together: two neighbouring vertices must not be removed in the same step, or the shortcuts between them are wrong.

This repository does not reimplement the authors' C++ system or their 96-core timings. Table 1 of the paper, on an 87-million-vertex North America graph, reports SPoCH preprocessing in 23.1 seconds against RoutingKit's 2,466 seconds, and a query time of 93.3 microseconds against Dijkstra's 7.20 seconds. The Python experiments are a smaller version of that comparison.

## Research question

How does contracting an independent set of vertices in parallel, instead of one vertex at a time, change preprocessing time and query cost as graph size and the number of workers change?

## What the project implements

1. Dijkstra, as the distance baseline.
2. Sequential contraction hierarchies: node order, witness search, shortcuts, and an upward query.
3. SPoCH contraction: an independent set of vertices per round, with batched witness search.
4. A check that every reported distance matches Dijkstra.

Python runs the independent-set step sequentially. The measured quantities are preprocessing time, witness searches, shortcuts, query time, settled vertices, and correctness. The authors' 96-core speedups are the reference, not a result this code claims.

## Layout

```text
PROPOSAL.md
README.md
requirements.txt
pyproject.toml
src/chresearch/     Dijkstra, sequential CH, and SPoCH
tests/              distance checks against Dijkstra
results/            tables, figures, and the measured summary
```

## Run

```bash
python3 -m pip install -r requirements.txt
PYTHONPATH=src python3 -m pytest
PYTHONPATH=src python3 -m chresearch
PYTHONPATH=src python3 -m chresearch.experiment
```

`python3 -m chresearch` prints one query on the small example graph. `python3 -m chresearch.experiment` rebuilds `results/`. Experiments use generated grids, k-NN graphs, and chains. No download is required. Results are written by the experiment code and are not filled in by hand.

## References

- Wan et al., ICS 2025. https://doi.org/10.1145/3721145.3725744
- Authors' code: https://github.com/ucrparlay/Parallel-Contraction-Hierarchy
- Geisberger, Sanders, Schultes, and Delling. Contraction Hierarchies: Faster and Simpler Hierarchical Routing in Road Networks. WEA 2008. https://doi.org/10.1007/978-3-540-68552-4_24
- ICS conference rank: A in ICORE 2026. https://portal.core.edu.au/conf-ranks/30/
