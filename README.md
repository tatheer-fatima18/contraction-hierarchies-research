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
4. A process-pool version of that witness search, with a sweep over the number of workers.
5. A check that every reported distance matches Dijkstra.

The expensive work in each round is the witness search. With one worker those searches stay in the parent process. With more workers the sources are split across processes from the Python standard library. Shortcut insertion stays in the parent process. Query cost does not depend on the worker count, because every worker count builds a hierarchy whose distances match Dijkstra.

Measurements: preprocessing time, query time, shortcuts created, vertices settled, witness searches, and correctness. The extension is when extra workers help, and when process overhead is larger than the saving. The authors' 96-core speedups are the reference, not a result this code claims.

## Layout

```text
PROPOSAL.md
README.md
requirements.txt
pyproject.toml
src/chresearch/     Dijkstra, sequential CH, SPoCH, and the worker sweep
tests/              distance checks against Dijkstra
results/            tables, figures, and the measured summary
```

## Run

```bash
python3 -m pip install -r requirements.txt
PYTHONPATH=src python3 -m pytest
PYTHONPATH=src python3 -m chresearch
PYTHONPATH=src python3 -m chresearch.stress
PYTHONPATH=src python3 -m chresearch.experiment
PYTHONPATH=src python3 -m chresearch.overhead
PYTHONPATH=src python3 -m chresearch.chains
```

`python3 -m chresearch` prints one query on the small example graph. `python3 -m chresearch.experiment` rebuilds `results/`, including `results/tables/workers.csv` and `results/figures/worker_speedup.png`. Experiments use generated grids, k-NN graphs, and chains. No download is required. Results are written by the experiment code and are not filled in by hand.

On macOS, a parallel build has to start from a guarded main module, which is how `python3 -m chresearch.experiment` is written. That is the usual multiprocessing rule for process spawn. Matplotlib is imported only when figures are written, so worker processes do not reload it.

## What the runs show

From `results/summary.md`, every checked distance matched Dijkstra, including every worker count.

On a 24×24 grid, classical contraction used 34,416 witness searches and SPoCH used 2,981. A query settled 188.3 vertices with the classical hierarchy, 65.6 with SPoCH, and 291.4 with Dijkstra. That query took 121.7 μs, 53.5 μs, and 153.1 μs.

The worker sweep uses grids from 16×16 to 64×64 and 1, 2, 4, and 8 processes. Query settled counts stay the same when the worker count changes. Preprocessing time does not. On the 16×16 grid, extra workers stay at or below 0.29× the one-worker time. On the 64×64 grid, 4 workers reach 1.24×, and 8 workers fall back to 1.09×. Process startup and pickling remove the gain on the smaller graphs.

`python3 -m chresearch.overhead` measures why, and writes `results/tables/overhead.csv`. About a third of a build is not witness search, so 4 workers could reach at most about 2× on the 64×64 grid. Starting the pool and copying the graph to the workers take up much of the rest.

`python3 -m chresearch.chains` explains why SPoCH is slow on chains, and writes `results/tables/chains.csv`. A chain numbered from end to end has tied scores, so SPoCH removes one vertex per round: 160 rounds for 160 vertices. With shuffled numbers the same chain takes 13 rounds.

Figures:

- `results/figures/grid_work.png` — construction searches and query cost as the grid grows
- `results/figures/knn_search_ratio.png` — how the search reduction scales with degree
- `results/figures/grid_rank.png` — contraction rank on an 8×8 grid, with one unpacked route drawn on top
- `results/figures/worker_speedup.png` — preprocessing time and speedup against worker count

## Python skills profile

- HackerRank Python (Basic) certificate: https://www.hackerrank.com/certificates/1603c78cdbb2
- HackerRank Problem Solving (Basic) certificate: https://www.hackerrank.com/certificates/25b8c92990f9

## Use of AI tools

Grok Build and Claude helped with coding. Claude also helped with testing and documentation.

## References

- Wan et al., ICS 2025. https://doi.org/10.1145/3721145.3725744
- Authors' code: https://github.com/ucrparlay/Parallel-Contraction-Hierarchy
- Geisberger, Sanders, Schultes, and Delling. Contraction Hierarchies: Faster and Simpler Hierarchical Routing in Road Networks. WEA 2008. https://doi.org/10.1007/978-3-540-68552-4_24
- ICS conference rank: A in ICORE 2026. https://portal.core.edu.au/conf-ranks/30/
