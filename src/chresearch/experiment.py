"""Run the laptop-scale comparison and write tables and figures.

The benchmark paper reports C++ construction times on graphs with millions
of vertices (Table 1 and Table 4). This script asks the same question on
graphs that fit a Python witness search: does batched local search build
an exact hierarchy with less witness-search work than pairwise contraction,
and do the resulting queries settle fewer vertices than Dijkstra?
"""

from __future__ import annotations

import csv
import random
import time
from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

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


def _queries(graph: DiGraph, seed: int) -> list[tuple[int, int]]:
    rng = random.Random(seed)
    return [(rng.randrange(graph.n), rng.randrange(graph.n)) for _ in range(QUERY_COUNT)]


def _evaluate(graph: DiGraph, hierarchy: ContractionHierarchy, queries: list[tuple[int, int]]) -> tuple[int, float, float, float, float]:
    mismatches = 0
    settled: list[int] = []
    base_settled: list[int] = []
    started = time.perf_counter()
    for source, target in queries:
        result = hierarchy.query(source, target)
        distance, base = dijkstra_to(graph, source, target)
        if result.distance != distance:
            mismatches += 1
        if distance < INF:
            settled.append(result.settled)
            base_settled.append(base)
    query_us = (time.perf_counter() - started) * 1e6 / len(queries)
    started = time.perf_counter()
    for source, target in queries:
        dijkstra_to(graph, source, target)
    base_us = (time.perf_counter() - started) * 1e6 / len(queries)
    mean_settled = sum(settled) / len(settled) if settled else 0
    mean_base = sum(base_settled) / len(base_settled) if base_settled else 0
    return mismatches, mean_settled, query_us, mean_base, base_us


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


def write_csv(rows: list[Row]) -> None:
    TABLES.mkdir(parents=True, exist_ok=True)
    path = TABLES / "runs.csv"
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(Row.__dataclass_fields__))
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


def write_figures(rows: list[Row]) -> None:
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


def _draw_rank_map() -> None:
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


def write_summary(rows: list[Row]) -> None:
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
            "Chain graphs are a control: each vertex has one in-neighbor, so batching",
            "has nothing to merge and the search counts match. Query work on a chain",
            "stays about the same as Dijkstra, because that hierarchy adds no shortcuts.",
            "",
        ]
    )
    path = ROOT / "results" / "summary.md"
    path.write_text("\n".join(lines))


def main() -> None:
    rows = collect()
    write_csv(rows)
    write_figures(rows)
    write_summary(rows)
    mismatches = sum(row.mismatches for row in rows)
    print(f"Wrote {TABLES / 'runs.csv'}")
    print(f"Total distance mismatches: {mismatches}")


if __name__ == "__main__":
    main()
