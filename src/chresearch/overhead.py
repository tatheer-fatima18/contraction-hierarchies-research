"""Measure why extra workers give little speedup.

Run with `PYTHONPATH=src python3 -m chresearch.overhead`.

A build with p workers should take about

    other work + searches / p + pool start-up + packing + unpacking / p

because only the witness searches run in the workers, and every round sends
each worker its own copy of the graph. Each part is timed on its own, then the
sum is compared with a real build that uses p workers.
"""

from __future__ import annotations

import csv
import pickle
import statistics
import time
from concurrent.futures import ProcessPoolExecutor

from chresearch import spoch
from chresearch.experiment import TABLES, TIMING_REPEATS
from chresearch.generate import grid_road
from chresearch.graph import DiGraph

WORKERS = 4
WIDTHS = (16, 40, 64)


def _identity(value: int) -> int:
    return value


def _build_seconds(graph: DiGraph, workers: int) -> float:
    started = time.perf_counter()
    spoch.build_spoch(graph, workers=workers)
    return time.perf_counter() - started


def _pool_seconds() -> float:
    """Start the pool, give every worker one trivial job, and stop it."""
    started = time.perf_counter()
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        list(pool.map(_identity, range(WORKERS)))
    return time.perf_counter() - started


def _search_share(graph: DiGraph) -> float:
    """Fraction of a one-worker build spent inside witness searches."""
    spent = 0.0
    original = spoch.WitnessSearch

    class TimedSearch(original):
        def distances(self, *args, **kwargs):
            nonlocal spent
            started = time.perf_counter()
            result = super().distances(*args, **kwargs)
            spent += time.perf_counter() - started
            return result

    spoch.WitnessSearch = TimedSearch
    try:
        total = _build_seconds(graph, 1)
    finally:
        spoch.WitnessSearch = original
    return spent / total


def _copy_seconds(graph: DiGraph) -> tuple[float, float, int]:
    """Time to pack and unpack what a build sends to the workers, and its bytes."""
    pack = unpack = 0.0
    size = 0
    original = spoch._local_search

    def measured(overlay, sources, affected, memo, search, theta, pool, workers):
        nonlocal pack, unpack, size
        jobs = spoch._witness_jobs(overlay, sources, affected, memo)
        if len(jobs) > 1:
            for chunk in spoch._split_jobs(jobs, WORKERS):
                started = time.perf_counter()
                data = pickle.dumps((overlay, chunk, theta))
                packed = time.perf_counter()
                pickle.loads(data)
                unpack += time.perf_counter() - packed
                pack += packed - started
                size += len(data)
        return original(overlay, sources, affected, memo, search, theta, pool, workers)

    spoch._local_search = measured
    try:
        spoch.build_spoch(graph)
    finally:
        spoch._local_search = original
    return pack, unpack, size


def measure(width: int) -> dict[str, float]:
    graph = grid_road(width, seed=1)
    median = statistics.median
    repeats = range(TIMING_REPEATS)
    one = median(_build_seconds(graph, 1) for _ in repeats)
    share = median(_search_share(graph) for _ in repeats)
    pool = median(_pool_seconds() for _ in repeats)
    copies = [_copy_seconds(graph) for _ in repeats]
    copy = median(pack + unpack / WORKERS for pack, unpack, _size in copies)
    ideal = one * (1 - share + share / WORKERS)
    return {
        "width": width,
        "workers": WORKERS,
        "one_worker_s": one,
        "search_share": share,
        "ideal_s": ideal,
        "pool_s": pool,
        "copy_s": copy,
        "copied_mb": copies[0][2] / 1e6,
        "estimate_s": ideal + pool + copy,
        "measured_s": median(_build_seconds(graph, WORKERS) for _ in repeats),
    }


def main() -> None:
    _build_seconds(grid_road(8, seed=1), WORKERS)  # warm up process spawning
    rows = [measure(width) for width in WIDTHS]
    path = TABLES / "overhead.csv"
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for row in rows:
        print("  ".join(f"{key} {value:.3f}" if isinstance(value, float) else f"{key} {value}" for key, value in row.items()))
    print(f"Wrote {path}")


if __name__ == "__main__":
    main()
