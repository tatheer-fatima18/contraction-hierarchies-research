# Contraction hierarchies, and what SPoCH changes

A Python research project on [Parallel Contraction Hierarchies Can Be Efficient and Scalable](https://doi.org/10.1145/3721145.3725744) (Wan, Dong, Wang, Zhu, Gu, and Sun, ICS 2025).

Contraction hierarchies preprocess a road network so that a later shortest-path query only walks *up* the hierarchy. Building that hierarchy is the expensive part. The classical algorithm runs a Dijkstra witness search for every pair of neighbors of the vertex it contracts. SPoCH batches those searches: one Dijkstra per source, reused for every affected neighbor, with memoized distances and deletion of edges that are no longer shortest.

The authors' implementation is C++ with ParlayLib, and Table 1 of the paper is a North America road graph with 87 million vertices: SPoCH builds the hierarchy in 23.1 seconds, RoutingKit in 2466 seconds, and a SPoCH query averages 93.3 microseconds against Dijkstra's 7.20 seconds. This repository does not repeat that run. It implements the same algorithms on grids, k-NN graphs, and chains, and checks three things the paper claims:

1. Batched local search performs fewer witness searches than one search per neighbor pair.
2. Distances stay identical to Dijkstra.
3. Query work stays well below a point-to-point Dijkstra search, except on chains, where there is nothing to batch.

The classical builder here is Algorithm 1 with edge difference as the score. It is not RoutingKit. Query comparisons below are against that builder and against Dijkstra, not against the C++ systems in Table 4.

## Layout

```text
PROPOSAL.md                 one-page Track A proposal
src/chresearch/search.py    witness search and point-to-point Dijkstra
src/chresearch/classical.py Algorithm 1
src/chresearch/spoch.py     Algorithms 2–6, run sequentially
src/chresearch/experiment.py  grids, k-NN degree sweep, chain control
results/summary.md          measured table
results/figures/            plots written by the experiment
```

## Run it

```bash
python3 -m pip install -r requirements.txt
PYTHONPATH=src python3 -m pytest
PYTHONPATH=src python3 -m chresearch
PYTHONPATH=src python3 -m chresearch.experiment
```

The demo prints one query on a five-vertex graph. The shortest path from 0 to 4 is `0 → 2 → 1 → 3 → 4` with distance 10, and both hierarchies return that path.

`pytest` checks both builders against Dijkstra, including a witness search that is allowed to settle only one vertex. A short search adds extra shortcuts. It must not change any distance.

## What the runs show

From `results/summary.md`, on a 24×24 grid (576 vertices), classical contraction used 34,416 witness searches and SPoCH used 2,981, about 11.5× fewer. A query settled 188 vertices with the classical hierarchy, 66 with SPoCH, and 291 with Dijkstra. All 40 checked distances matched.

On 80-vertex k-NN graphs the gap grows with degree, which is the paper's reason for including k-NN inputs. At out-degree 12, classical contraction used 59,229 searches and SPoCH used 279. Mean query cost stayed almost the same (30.2 vertices settled versus 29.6).

Directed chains are the control. Each vertex has a single in-neighbor, so the two builders run the same number of searches, and the hierarchy does not beat Dijkstra. That is the expected case: batching only helps when many witness searches share a source.

Figures:

- `results/figures/grid_work.png` — construction searches and query cost as the grid grows
- `results/figures/knn_search_ratio.png` — how the search reduction scales with degree
- `results/figures/grid_rank.png` — contraction rank on an 8×8 grid, with one unpacked route drawn on top

Re-running the experiment overwrites the table and the figures. The mismatch column has to stay at zero.

## Algorithm map

| Paper | Code |
|---|---|
| Algorithm 1, classical construction | `build_classical` |
| Algorithm 3, local search with batching, memoization, and pruning | `_local_search`, `_prune` |
| Algorithm 4, edge-difference score | `_rescore` |
| Algorithm 5, independent set of local score minima | `_select` |
| Algorithm 6, contract that set and record the next witness sources | `_contract` |
| Section 5, upward bidirectional query | `ContractionHierarchy.query` |

Witness distances are upper bounds. The overlay never lengthens a shortest path, because a vertex is removed only after shortcuts replace the paths through it, and an edge is deleted only when a strictly shorter path is already known. A missing or infinite witness adds the shortcut, which is the paper's rule when a search stops early.

## References

- Wan et al., ICS 2025. https://doi.org/10.1145/3721145.3725744
- Authors' code: https://github.com/ucrparlay/Parallel-Contraction-Hierarchy
- Geisberger, Sanders, Schultes, and Delling. Contraction Hierarchies: Faster and Simpler Hierarchical Routing in Road Networks. WEA 2008. https://doi.org/10.1007/978-3-540-68552-4_24
