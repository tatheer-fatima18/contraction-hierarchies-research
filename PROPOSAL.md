# Track A Research Proposal

## Title

Performance evaluation of sequential and parallel contraction hierarchies for shortest-path routing

### 1. Benchmark paper

Zijin Wan, Xiaojun Dong, Letong Wang, Enzuo Zhu, Yan Gu, and Yihan Sun. *Parallel Contraction Hierarchies Can Be Efficient and Scalable.* Proceedings of the 39th ACM International Conference on Supercomputing (ICS 2025), Salt Lake City, 8–11 June 2025, pages 670–688.

- DOI: https://doi.org/10.1145/3721145.3725744
- PDF: https://hpcrl.github.io/ICS2025-webpage/program/Proceedings_ICS25/ics25-5.pdf
- arXiv: https://arxiv.org/abs/2412.18008
- Code: https://github.com/ucrparlay/Parallel-Contraction-Hierarchy

ICS is ranked A in the ICORE 2026 conference ranking (and was ranked A in CORE 2023). The paper was a best-paper finalist. It builds on contraction hierarchies (Geisberger, Sanders, Schultes, and Delling, WEA 2008). The 2025 paper is the benchmark.

### 2. Result to reproduce

Table 1, North America road network (87 million vertices, 113 million edges):

| Method | Preprocessing | Query |
|---|---:|---:|
| Dijkstra | — | 7.20 s |
| RoutingKit (sequential CH) | 2466 s | 79.1 μs |
| SPoCH (parallel) | 23.1 s | 93.3 μs |

The abstract reports 11–68× faster construction than the best sequential baseline, and 3.8–41× faster than the best parallel baseline, with query time staying competitive. Those numbers come from a C++ run on 96 cores. This project does not claim those speedups. It reproduces the comparison the table is making: sequential contraction against contraction of an independent set, on graphs that fit a laptop, with distances checked against Dijkstra.

### 3. Research question

How does contracting an independent set of vertices in parallel, instead of one vertex at a time, change contraction-hierarchy preprocessing time and query cost as graph size and the number of workers change?

### 4. Data and compute

No external dataset. Synthetic graphs in the same families as the paper: road-like grids, directed k-NN graphs, and chains. Python 3, NumPy, and Matplotlib. Parallel contraction uses the standard library. The script is meant to run on a laptop or Google Colab. The authors' C++ repository is the reference, not a dependency.

### 5. Plan

**By 4 December:** Dijkstra, sequential contraction (node order, witness search, shortcuts), and tests that distances match.

**By 18 December:** contract an independent set of vertices in parallel, sweep the number of workers, record preprocessing time, query time, shortcuts, and settled vertices, and write the 4–6 page report. The extension is how speedup depends on graph size and worker count, including the cases where process overhead removes the gain.

**Fallback:** If the parallel schedule cannot be shown to preserve distances, report sequential contraction against Dijkstra only, and state that limit.
