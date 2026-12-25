"""Run the laptop-scale comparison and write tables and figures.

The benchmark paper reports C++ construction times on graphs with millions
of vertices (Table 1 and Table 4). This script asks two laptop-scale
questions:

1. Does batched local search build an exact hierarchy with less
   witness-search work than pairwise contraction, and do the resulting
   queries settle fewer vertices than Dijkstra?
2. When the witness searches of one contraction round run on several
   worker processes, does preprocessing get faster as graph size and the
   number of workers change, or does process overhead remove the gain?
"""

from __future__ import annotations

import csv
import os
import random
import statistics
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from chresearch.classical import build_classical
from chresearch.generate import directed_chain, grid_road, knn_graph
from chresearch.graph import DiGraph
from chresearch.hierarchy import ContractionHierarchy
from chresearch.search import INF, dijkstra_to
from chresearch.spoch import build_spoch

ROOT = Path(__file__).resolve().parents[2]
TABLES = ROOT / "results" / "tables"
FIGURES = ROOT / "results" / "figures"
QUERY_COUNT = 40
TIMING_REPEATS = 3
QUERY_REPEATS = 15
WORKER_GRID_WIDTHS = (16, 24, 32, 40, 48, 64)


@dataclass
class Row:
    family: str
    label: str
    vertices: int
    edges: int
    parameter: int
    method: str
    build_seconds: float
    witness_searches: int
    shortcuts: int
    ch_edges: int
    rounds: int
    pruned: int
    mismatches: int
    mean_settled: float
    mean_query_us: float
    dijkstra_settled: float
    dijkstra_query_us: float


@dataclass
class WorkerRow:
    label: str
    vertices: int
    edges: int
    width: int
    workers: int
    build_seconds: float
    speedup: float
    witness_searches: int
    shortcuts: int
    mismatches: int
    mean_settled: float
    mean_query_us: float


def worker_counts() -> list[int]:
    """1, 2, 4, and the machine's CPU count when that adds a larger size."""
    counts = [1, 2, 4]
    cpus = os.cpu_count() or 1
    if cpus not in counts and cpus > 1:
        counts.append(cpus)
    return counts


def _queries(graph: DiGraph, seed: int) -> list[tuple[int, int]]:
    rng = random.Random(seed)
    return [(rng.randrange(graph.n), rng.randrange(graph.n)) for _ in range(QUERY_COUNT)]


def _median_query_us(run: Callable[[int, int], object], queries: list[tuple[int, int]]) -> float:
    """Mean microseconds per query, as the median over repeated passes."""
    passes: list[float] = []
    for _ in range(QUERY_REPEATS):
        started = time.perf_counter()
        for source, target in queries:
            run(source, target)
        passes.append((time.perf_counter() - started) * 1e6 / len(queries))
    return statistics.median(passes)


def _evaluate(graph: DiGraph, hierarchy: ContractionHierarchy, queries: list[tuple[int, int]]) -> tuple[int, float, float, float, float]:
    mismatches = 0
    settled: list[int] = []
    base_settled: list[int] = []
    for source, target in queries:
        result = hierarchy.query(source, target)
        distance, base = dijkstra_to(graph, source, target)
        if result.distance != distance:
            mismatches += 1
        if distance < INF:
            settled.append(result.settled)
            base_settled.append(base)
    # Timed apart from the correctness check, so neither time includes the other.
    query_us = _median_query_us(hierarchy.query, queries)
    base_us = _median_query_us(lambda source, target: dijkstra_to(graph, source, target), queries)
    mean_settled = sum(settled) / len(settled) if settled else 0
    mean_base = sum(base_settled) / len(base_settled) if base_settled else 0
    return mismatches, mean_settled, query_us, mean_base, base_us


def _median_build(graph: DiGraph, workers: int) -> tuple[ContractionHierarchy, float]:
    times: list[float] = []
    hierarchy: ContractionHierarchy | None = None
    for _ in range(TIMING_REPEATS):
        started = time.perf_counter()
        hierarchy = build_spoch(graph, workers=workers)
        times.append(time.perf_counter() - started)
    assert hierarchy is not None
    return hierarchy, statistics.median(times)


def _run_graph(family: str, label: str, parameter: int, graph: DiGraph, seed: int) -> list[Row]:
    queries = _queries(graph, seed)
    rows: list[Row] = []
    # Dijkstra numbers are identical for both builders; computed with the first.
    dijkstra_settled = 0.0
    dijkstra_us = 0.0
    for method, build in (("classical", build_classical), ("spoch", build_spoch)):
        hierarchy = build(graph)
        mismatches, mean_settled, query_us, dijkstra_settled, dijkstra_us = _evaluate(graph, hierarchy, queries)
        stats = hierarchy.stats
        rows.append(
            Row(
                family=family,
                label=label,
                vertices=graph.n,
                edges=graph.edge_count(),
                parameter=parameter,
                method=method,
                build_seconds=stats.seconds,
                witness_searches=stats.witness_searches,
                shortcuts=stats.shortcuts_added,
                ch_edges=stats.ch_edges,
                rounds=stats.rounds,
                pruned=stats.edges_pruned,
                mismatches=mismatches,
                mean_settled=mean_settled,
                mean_query_us=query_us,
                dijkstra_settled=dijkstra_settled,
                dijkstra_query_us=dijkstra_us,
            )
        )
        print(
            f"{label:16} {method:10} build {stats.seconds:6.3f}s  "
            f"wps {stats.witness_searches:7}  settled {mean_settled:6.1f}  "
            f"mismatches {mismatches}"
        )
    return rows


def collect() -> list[Row]:
    rows: list[Row] = []
    for width in (8, 12, 16, 20, 24):
        rows.extend(_run_graph("grid", f"{width}x{width} grid", width, grid_road(width, seed=1), seed=10 + width))
    for k in (2, 4, 8, 12):
        rows.extend(_run_graph("knn", f"k-NN k={k}", k, knn_graph(80, k, seed=2), seed=40 + k))
    for length in (40, 80, 160):
        rows.extend(_run_graph("chain", f"chain n={length}", length, directed_chain(length, seed=3), seed=80))
    return rows


def collect_workers() -> list[WorkerRow]:
    rows: list[WorkerRow] = []
    counts = worker_counts()
    # Start each pool size once before the timed sweep so import and spawn
    # cost is not charged only to the first measured graph.
    warmup = grid_road(8, seed=1)
    for workers in counts:
        build_spoch(warmup, workers=workers)
    for width in WORKER_GRID_WIDTHS:
        graph = grid_road(width, seed=1)
        queries = _queries(graph, seed=100 + width)
        baseline = 0.0
        for workers in counts:
            hierarchy, seconds = _median_build(graph, workers)
            if workers == 1:
                baseline = seconds
            mismatches, mean_settled, query_us, _base_settled, _base_us = _evaluate(graph, hierarchy, queries)
            speedup = baseline / seconds if seconds else 0.0
            rows.append(
                WorkerRow(
                    label=f"{width}x{width} grid",
                    vertices=graph.n,
                    edges=graph.edge_count(),
                    width=width,
                    workers=workers,
                    build_seconds=seconds,
                    speedup=speedup,
                    witness_searches=hierarchy.stats.witness_searches,
                    shortcuts=hierarchy.stats.shortcuts_added,
                    mismatches=mismatches,
                    mean_settled=mean_settled,
                    mean_query_us=query_us,
                )
            )
            print(
                f"{width}x{width} grid     workers={workers:<2} "
                f"build {seconds:6.3f}s  speedup {speedup:4.2f}  "
                f"mismatches {mismatches}"
            )
    return rows


def write_csv(rows: list[Row]) -> None:
    TABLES.mkdir(parents=True, exist_ok=True)
    path = TABLES / "runs.csv"
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(Row.__dataclass_fields__))
        writer.writeheader()
        for row in rows:
            writer.writerow(row.__dict__)


def write_worker_csv(rows: list[WorkerRow]) -> None:
    TABLES.mkdir(parents=True, exist_ok=True)
    path = TABLES / "workers.csv"
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(WorkerRow.__dataclass_fields__))
        writer.writeheader()
        for row in rows:
            writer.writerow(row.__dict__)


def _pair(rows: list[Row], family: str) -> list[tuple[Row, Row]]:
    grouped: dict[str, dict[str, Row]] = {}
    for row in rows:
        if row.family != family:
            continue
        grouped.setdefault(row.label, {})[row.method] = row
    return [(item["classical"], item["spoch"]) for item in grouped.values()]


def _pyplot():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    return plt


def write_figures(rows: list[Row], worker_rows: list[WorkerRow]) -> None:
    plt = _pyplot()
    FIGURES.mkdir(parents=True, exist_ok=True)
    grids = _pair(rows, "grid")
    knns = _pair(rows, "knn")
    widths = [row.parameter for row, _spoch in grids]

    figure, axes = plt.subplots(1, 2, figsize=(9.2, 3.8))
    axes[0].plot(widths, [row.witness_searches for row, _ in grids], "o-", label="Classical, one search per pair")
    axes[0].plot(widths, [row.witness_searches for _, row in grids], "s-", label="SPoCH local search")
    axes[0].set_xlabel("Grid width")
    axes[0].set_ylabel("Witness-path searches")
    axes[0].set_yscale("log")
    axes[0].set_title("Construction work on road grids")
    axes[0].legend(frameon=False, fontsize=8)
    axes[1].plot(widths, [row.dijkstra_settled for row, _ in grids], "o-", label="Dijkstra s-t")
    axes[1].plot(widths, [row.mean_settled for row, _ in grids], "s-", label="Classical CH query")
    axes[1].plot(widths, [row.mean_settled for _, row in grids], "^-", label="SPoCH CH query")
    axes[1].set_xlabel("Grid width")
    axes[1].set_ylabel("Mean vertices settled")
    axes[1].set_title("Query work, 40 random pairs")
    axes[1].legend(frameon=False, fontsize=8)
    figure.tight_layout()
    figure.savefig(FIGURES / "grid_work.png", dpi=160)
    plt.close(figure)

    figure, axis = plt.subplots(figsize=(5.4, 3.6))
    ks = [row.parameter for row, _ in knns]
    ratio = [classical.witness_searches / spoch.witness_searches for classical, spoch in knns]
    axis.bar([str(k) for k in ks], ratio, color="#3d5a40")
    axis.set_xlabel("Out-degree k")
    axis.set_ylabel("Classical searches / SPoCH searches")
    axis.set_title("Batching pays more as k-NN graphs get denser")
    figure.tight_layout()
    figure.savefig(FIGURES / "knn_search_ratio.png", dpi=160)
    plt.close(figure)

    _draw_rank_map()
    _draw_worker_figures(worker_rows)


def _draw_worker_figures(rows: list[WorkerRow]) -> None:
    plt = _pyplot()
    widths = sorted({row.width for row in rows})
    counts = sorted({row.workers for row in rows})
    figure, axes = plt.subplots(1, 2, figsize=(9.2, 3.8))
    for width in widths:
        series = [row for row in rows if row.width == width]
        series.sort(key=lambda row: row.workers)
        axes[0].plot(
            [row.workers for row in series],
            [row.build_seconds for row in series],
            "o-",
            label=f"{width}×{width}",
        )
        axes[1].plot(
            [row.workers for row in series],
            [row.speedup for row in series],
            "o-",
            label=f"{width}×{width}",
        )
    axes[0].set_xlabel("Worker processes")
    axes[0].set_ylabel("Median preprocessing time (s)")
    axes[0].set_title("Build time against worker count")
    axes[0].set_xticks(counts)
    axes[0].legend(frameon=False, fontsize=7, ncol=2)
    axes[1].axhline(1.0, color="#666666", linewidth=1)
    axes[1].set_xlabel("Worker processes")
    axes[1].set_ylabel("Speedup against 1 worker")
    axes[1].set_title("Speedup against sequential SPoCH")
    axes[1].set_xticks(counts)
    axes[1].legend(frameon=False, fontsize=7, ncol=2)
    figure.tight_layout()
    figure.savefig(FIGURES / "worker_speedup.png", dpi=160)
    plt.close(figure)


def _draw_rank_map() -> None:
    plt = _pyplot()
    width = 8
    graph = grid_road(width, seed=1)
    hierarchy = build_spoch(graph)
    result = hierarchy.query(0, graph.n - 1)
    rank = [hierarchy.rank[y * width + x] for y in range(width) for x in range(width)]
    grid = [rank[y * width : (y + 1) * width] for y in range(width)]
    figure, axis = plt.subplots(figsize=(4.4, 4.2))
    image = axis.imshow(grid, cmap="cividis", origin="upper")
    if result.path:
        xs = [node % width for node in result.path]
        ys = [node // width for node in result.path]
        axis.plot(xs, ys, color="white", linewidth=2)
        axis.scatter([xs[0], xs[-1]], [ys[0], ys[-1]], c=["#7dce82", "#e07a5f"], s=36, zorder=3)
    axis.set_title("SPoCH rank on an 8×8 grid")
    axis.set_xticks(range(width))
    axis.set_yticks(range(width))
    figure.colorbar(image, ax=axis, fraction=0.046, pad=0.04, label="Contraction rank")
    figure.tight_layout()
    figure.savefig(FIGURES / "grid_rank.png", dpi=160)
    plt.close(figure)


def write_summary(rows: list[Row], worker_rows: list[WorkerRow]) -> None:
    lines = [
        "# Measured results",
        "",
        "Every distance below was checked against point-to-point Dijkstra.",
        "A mismatch count above zero means the hierarchy dropped a shortest path.",
        "Witness-path searches are the construction-work metric from Wan et al.:",
        "classical contraction runs one search per neighbor pair, and SPoCH runs",
        "one search per source in the batched local-search step.",
        "",
        "| Graph | Classical searches | SPoCH searches | Search ratio | Classical settled | SPoCH settled | Dijkstra settled | Mismatches |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    families = ("grid", "knn", "chain")
    for family in families:
        for classical, spoch in _pair(rows, family):
            ratio = classical.witness_searches / spoch.witness_searches if spoch.witness_searches else 0
            lines.append(
                f"| {classical.label} | {classical.witness_searches} | {spoch.witness_searches} | "
                f"{ratio:.1f}× | {classical.mean_settled:.1f} | {spoch.mean_settled:.1f} | "
                f"{classical.dijkstra_settled:.1f} | {classical.mismatches + spoch.mismatches} |"
            )
    lines.extend(
        [
            "",
            "Search ratio is classical witness searches divided by SPoCH witness searches.",
            "Settled columns are the mean over the reachable pairs among 40 random s-t queries.",
            "Chains are numbered from end to end and their scores tie, so SPoCH contracts",
            "one vertex per round and the search counts match. `chresearch.chains` repeats",
            "them with shuffled numbers. Query work on a chain",
            "stays about the same as Dijkstra, because that hierarchy adds no shortcuts.",
            "",
            "## Worker sweep",
            "",
            "Each preprocessing time is the median of three builds. Speedup is the",
            "one-worker time divided by that worker count's time. Query time and",
            "settled vertices come from the same hierarchy. Distances were checked",
            "against Dijkstra for every worker count.",
            "",
            "| Graph | Workers | Build (s) | Speedup | Searches | Shortcuts | Query settled | Query (μs) | Mismatches |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for row in worker_rows:
        lines.append(
            f"| {row.label} | {row.workers} | {row.build_seconds:.3f} | {row.speedup:.2f}× | "
            f"{row.witness_searches} | {row.shortcuts} | {row.mean_settled:.1f} | "
            f"{row.mean_query_us:.1f} | {row.mismatches} |"
        )
    extra = [row for row in worker_rows if row.workers > 1]
    best = max(extra, key=lambda row: row.speedup)
    small = [row for row in extra if row.width == min(WORKER_GRID_WIDTHS)]
    small_best = max(small, key=lambda row: row.speedup)
    lines.extend(
        [
            "",
            f"The largest speedup from extra workers is {best.speedup:.2f}× on the {best.label} "
            f"with {best.workers} workers.",
            f"On the {small_best.label}, extra workers stay at or below "
            f"{small_best.speedup:.2f}×, so process startup and pickling cost more than they save.",
            "",
        ]
    )
    path = ROOT / "results" / "summary.md"
    path.write_text("\n".join(lines))


def main() -> None:
    rows = collect()
    worker_rows = collect_workers()
    write_csv(rows)
    write_worker_csv(worker_rows)
    write_figures(rows, worker_rows)
    write_summary(rows, worker_rows)
    mismatches = sum(row.mismatches for row in rows) + sum(row.mismatches for row in worker_rows)
    print(f"Wrote {TABLES / 'runs.csv'}")
    print(f"Wrote {TABLES / 'workers.csv'}")
    print(f"Total distance mismatches: {mismatches}")


if __name__ == "__main__":
    main()
