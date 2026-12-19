# Measured results

Every distance below was checked against point-to-point Dijkstra.
A mismatch count above zero means the hierarchy dropped a shortest path.
Witness-path searches are the construction-work metric from Wan et al.:
classical contraction runs one search per neighbor pair, and SPoCH runs
one search per source in the batched local-search step.

| Graph | Classical searches | SPoCH searches | Search ratio | Classical settled | SPoCH settled | Dijkstra settled | Mismatches |
|---|---:|---:|---:|---:|---:|---:|---:|
| 8x8 grid | 2362 | 222 | 10.6× | 24.8 | 18.0 | 34.8 | 0 |
| 12x12 grid | 6760 | 636 | 10.6× | 54.6 | 27.2 | 72.7 | 0 |
| 16x16 grid | 11942 | 1163 | 10.3× | 101.4 | 41.4 | 130.9 | 0 |
| 20x20 grid | 21200 | 1843 | 11.5× | 131.7 | 52.6 | 193.6 | 0 |
| 24x24 grid | 34416 | 2981 | 11.5× | 188.3 | 65.6 | 291.4 | 0 |
| k-NN k=2 | 443 | 121 | 3.7× | 9.0 | 9.0 | 14.0 | 0 |
| k-NN k=4 | 3360 | 228 | 14.7× | 13.5 | 13.4 | 32.6 | 0 |
| k-NN k=8 | 21194 | 310 | 68.4× | 24.2 | 21.4 | 35.8 | 0 |
| k-NN k=12 | 59229 | 279 | 212.3× | 30.2 | 29.6 | 41.7 | 0 |
| chain n=40 | 38 | 38 | 1.0× | 14.9 | 14.9 | 13.9 | 0 |
| chain n=80 | 78 | 78 | 1.0× | 29.0 | 29.0 | 28.0 | 0 |
| chain n=160 | 158 | 158 | 1.0× | 56.1 | 56.1 | 55.1 | 0 |

Search ratio is classical witness searches divided by SPoCH witness searches.
Settled columns are the mean over the reachable pairs among 40 random s-t queries.
Chain graphs are a control: each vertex has one in-neighbor, so batching
has nothing to merge and the search counts match. Query work on a chain
stays about the same as Dijkstra, because that hierarchy adds no shortcuts.
