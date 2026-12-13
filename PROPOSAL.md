# Track A Research Proposal

## Title

Does batched witness search make contraction hierarchies cheaper to build?

### 1. Benchmark paper

Zijin Wan, Xiaojun Dong, Letong Wang, Enzuo Zhu, Yan Gu, and Yihan Sun. *Parallel Contraction Hierarchies Can Be Efficient and Scalable.* Proceedings of the 39th ACM International Conference on Supercomputing (ICS 2025), Salt Lake City, 8–11 June 2025, pages 670–688.

- DOI: https://doi.org/10.1145/3721145.3725744
- PDF: https://hpcrl.github.io/ICS2025-webpage/program/Proceedings_ICS25/ics25-5.pdf
- Code and data: https://github.com/ucrparlay/Parallel-Contraction-Hierarchy

ICS is the ACM conference on supercomputing. The authors list this paper as a best-paper finalist. The algorithm, SPoCH, is a parallel construction of contraction hierarchies (Geisberger, Sanders, Schultes, and Delling, WEA 2008). The 2008 paper is the source of the classical algorithm. The 2025 paper is the benchmark, because the course asks for a paper from 2022 onward.

### 2. Result to reproduce

Table 1, North America road network (87 million vertices, 113 million edges):

| Method | Preprocessing | Query |
|---|---:|---:|
| Dijkstra | — | 7.20 s |
| RoutingKit (sequential CH) | 2466 s | 79.1 μs |
| SPoCH (parallel) | 23.1 s | 93.3 μs |

The abstract reports 11–68× faster construction than the best sequential baseline across 16 graphs, with query time and hierarchy size staying competitive (Figure 4 and Figure 5).

This project does not re-run that C++ experiment on a 96-core machine. It reproduces Algorithms 1–6 in Python and checks the same comparison at laptop scale: construction work, exact distances, and query work.

### 3. Research question

On road-like grids and k-NN graphs, does SPoCH's batched local search reduce the number of witness-path searches relative to classical one-pair contraction as average degree grows, while every query distance stays equal to Dijkstra and the number of vertices a query settles stays in the same range?

### 4. Data and compute

No external dataset. The graphs follow the paper's families at small size:

- four-connected grids, the road-network case
- directed k-NN graphs, the paper's degree sweep
- directed chains, the paper's control, where each contraction has only one witness search

Python 3, NumPy, and Matplotlib. No GPU. The full script finishes in a few seconds on a laptop and is the same command in Google Colab. The authors' C++ repository is the reference for the algorithm, not a library this project imports.

### 5. Plan

**By 4 December:** Dijkstra, classical contraction (Algorithm 1), and tests that distances match.

**By 18 December:** SPoCH local search (Algorithms 2–6), the degree sweep, figures, and a 4–6 page IEEE writeup of the measured results. The code, tests, and `results/summary.md` in this repository are that experimental record.

**Fallback:** If batched contraction cannot be shown to preserve distances, report only classical contraction against Dijkstra. The tests require a mismatch count of zero before a configuration is discussed as a hierarchy.
