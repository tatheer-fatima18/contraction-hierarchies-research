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
Chains are numbered from end to end and their scores tie, so SPoCH contracts
one vertex per round and the search counts match. `chresearch.chains` repeats
them with shuffled numbers. Query work on a chain
stays about the same as Dijkstra, because that hierarchy adds no shortcuts.

## Worker sweep

Each preprocessing time is the median of three builds. Speedup is the
one-worker time divided by that worker count's time. Query time and
settled vertices come from the same hierarchy. Distances were checked
against Dijkstra for every worker count.

| Graph | Workers | Build (s) | Speedup | Searches | Shortcuts | Query settled | Query (μs) | Mismatches |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 16x16 grid | 1 | 0.029 | 1.00× | 1163 | 876 | 37.6 | 24.5 | 0 |
| 16x16 grid | 2 | 0.101 | 0.29× | 1163 | 876 | 37.6 | 24.7 | 0 |
| 16x16 grid | 4 | 0.106 | 0.27× | 1163 | 876 | 37.6 | 24.6 | 0 |
| 16x16 grid | 8 | 0.141 | 0.21× | 1163 | 876 | 37.6 | 24.7 | 0 |
| 24x24 grid | 1 | 0.086 | 1.00× | 2981 | 2216 | 69.5 | 50.1 | 0 |
| 24x24 grid | 2 | 0.152 | 0.56× | 2981 | 2216 | 69.5 | 50.1 | 0 |
| 24x24 grid | 4 | 0.148 | 0.58× | 2981 | 2216 | 69.5 | 49.3 | 0 |
| 24x24 grid | 8 | 0.196 | 0.44× | 2981 | 2216 | 69.5 | 52.2 | 0 |
| 32x32 grid | 1 | 0.182 | 1.00× | 5499 | 4608 | 100.2 | 84.0 | 0 |
| 32x32 grid | 2 | 0.224 | 0.81× | 5499 | 4608 | 100.2 | 78.1 | 0 |
| 32x32 grid | 4 | 0.211 | 0.86× | 5499 | 4608 | 100.2 | 81.4 | 0 |
| 32x32 grid | 8 | 0.271 | 0.67× | 5499 | 4608 | 100.2 | 84.5 | 0 |
| 40x40 grid | 1 | 0.357 | 1.00× | 9320 | 7898 | 111.8 | 109.5 | 0 |
| 40x40 grid | 2 | 0.363 | 0.98× | 9320 | 7898 | 111.8 | 106.6 | 0 |
| 40x40 grid | 4 | 0.330 | 1.08× | 9320 | 7898 | 111.8 | 105.1 | 0 |
| 40x40 grid | 8 | 0.394 | 0.91× | 9320 | 7898 | 111.8 | 103.3 | 0 |
| 48x48 grid | 1 | 0.542 | 1.00× | 13435 | 11342 | 156.0 | 154.4 | 0 |
| 48x48 grid | 2 | 0.515 | 1.05× | 13435 | 11342 | 156.0 | 151.5 | 0 |
| 48x48 grid | 4 | 0.467 | 1.16× | 13435 | 11342 | 156.0 | 148.0 | 0 |
| 48x48 grid | 8 | 0.536 | 1.01× | 13435 | 11342 | 156.0 | 152.7 | 0 |
| 64x64 grid | 1 | 1.169 | 1.00× | 25053 | 21154 | 244.3 | 258.2 | 0 |
| 64x64 grid | 2 | 1.044 | 1.12× | 25053 | 21154 | 244.3 | 259.2 | 0 |
| 64x64 grid | 4 | 0.945 | 1.24× | 25053 | 21154 | 244.3 | 264.6 | 0 |
| 64x64 grid | 8 | 1.072 | 1.09× | 25053 | 21154 | 244.3 | 261.8 | 0 |

The largest speedup from extra workers is 1.24× on the 64x64 grid with 4 workers.
On the 16x16 grid, extra workers stay at or below 0.29×, so process startup and pickling cost more than they save.
