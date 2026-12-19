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

## Worker sweep

Each preprocessing time is the median of three builds. Speedup is the
one-worker time divided by that worker count's time. Query time and
settled vertices come from the same hierarchy. Distances were checked
against Dijkstra for every worker count.

| Graph | Workers | Build (s) | Speedup | Searches | Shortcuts | Query settled | Query (μs) | Mismatches |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 16x16 grid | 1 | 0.028 | 1.00× | 1163 | 876 | 37.6 | 98.6 | 0 |
| 16x16 grid | 2 | 0.104 | 0.27× | 1163 | 876 | 37.6 | 95.0 | 0 |
| 16x16 grid | 4 | 0.102 | 0.27× | 1163 | 876 | 37.6 | 94.9 | 0 |
| 16x16 grid | 8 | 0.139 | 0.20× | 1163 | 876 | 37.6 | 94.2 | 0 |
| 24x24 grid | 1 | 0.080 | 1.00× | 2981 | 2216 | 69.5 | 207.9 | 0 |
| 24x24 grid | 2 | 0.146 | 0.55× | 2981 | 2216 | 69.5 | 216.3 | 0 |
| 24x24 grid | 4 | 0.142 | 0.56× | 2981 | 2216 | 69.5 | 222.1 | 0 |
| 24x24 grid | 8 | 0.185 | 0.43× | 2981 | 2216 | 69.5 | 210.0 | 0 |
| 32x32 grid | 1 | 0.170 | 1.00× | 5499 | 4608 | 100.2 | 383.1 | 0 |
| 32x32 grid | 2 | 0.213 | 0.80× | 5499 | 4608 | 100.2 | 392.6 | 0 |
| 32x32 grid | 4 | 0.204 | 0.83× | 5499 | 4608 | 100.2 | 391.5 | 0 |
| 32x32 grid | 8 | 0.251 | 0.68× | 5499 | 4608 | 100.2 | 381.8 | 0 |
| 40x40 grid | 1 | 0.342 | 1.00× | 9320 | 7898 | 111.8 | 535.9 | 0 |
| 40x40 grid | 2 | 0.349 | 0.98× | 9320 | 7898 | 111.8 | 502.9 | 0 |
| 40x40 grid | 4 | 0.323 | 1.06× | 9320 | 7898 | 111.8 | 540.1 | 0 |
| 40x40 grid | 8 | 0.382 | 0.90× | 9320 | 7898 | 111.8 | 524.1 | 0 |
| 48x48 grid | 1 | 0.524 | 1.00× | 13435 | 11342 | 156.0 | 897.7 | 0 |
| 48x48 grid | 2 | 0.497 | 1.05× | 13435 | 11342 | 156.0 | 907.4 | 0 |
| 48x48 grid | 4 | 0.448 | 1.17× | 13435 | 11342 | 156.0 | 930.0 | 0 |
| 48x48 grid | 8 | 0.527 | 0.99× | 13435 | 11342 | 156.0 | 899.2 | 0 |
| 64x64 grid | 1 | 1.108 | 1.00× | 25053 | 21154 | 244.3 | 1766.7 | 0 |
| 64x64 grid | 2 | 1.001 | 1.11× | 25053 | 21154 | 244.3 | 1595.0 | 0 |
| 64x64 grid | 4 | 0.926 | 1.20× | 25053 | 21154 | 244.3 | 1739.6 | 0 |
| 64x64 grid | 8 | 1.048 | 1.06× | 25053 | 21154 | 244.3 | 1679.8 | 0 |

The largest speedup from extra workers is 1.20× on the 64x64 grid with 4 workers.
On the 16x16 grid, extra workers stay at or below 0.27×, so process startup and pickling cost more than they save.
