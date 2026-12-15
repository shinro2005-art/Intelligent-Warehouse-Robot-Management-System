"""Draw the charts of the report from the result files (needs matplotlib).

    python -m experiments.charts
"""

from __future__ import annotations

import csv
from statistics import mean, median

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

from warehouse.csp import METHODS
from warehouse.motion import ATTACHMENTS

from .common import RESULTS_DIR
from .instances import FLOORS, OPENNESS, SERIES, SIZES
from .run_csp import TIME_LIMIT
from .run_search import ALGORITHMS

COLORS = ("#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac")
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"

plt.rcParams.update(
    {
        "font.size": 10,
        "text.color": INK,
        "axes.edgecolor": GRID,
        "axes.labelcolor": MUTED,
        "axes.titlesize": 11,
        "axes.titlelocation": "left",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.axisbelow": True,
        "axes.grid": True,
        "axes.grid.axis": "y",
        "grid.color": GRID,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "legend.frameon": False,
    }
)


def read(name: str) -> list[dict[str, str]]:
    with open(RESULTS_DIR / name, newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def save(figure: plt.Figure, name: str) -> None:
    figure.savefig(RESULTS_DIR / name, dpi=150, bbox_inches="tight")
    plt.close(figure)
    print(name)


def grouped_bars(ax, groups, series, value, label, labelled=None) -> None:
    """``value(group, name)`` is drawn for every name in ``series``. Only the
    bars for which ``labelled(group, name)`` is true get a number."""
    width = 0.8 / len(series)
    for i, name in enumerate(series):
        xs = [g + (i - (len(series) - 1) / 2) * width for g in range(len(groups))]
        ys = [value(group, name) for group in groups]
        ax.bar(xs, ys, width * 0.88, color=COLORS[i], label=name)
        for group, x, y in zip(groups, xs, ys):
            if labelled is not None and not labelled(group, name):
                continue
            ax.annotate(
                label(y), (x, y), (0, 2), textcoords="offset points",
                ha="center", fontsize=7, color=MUTED,
            )
    ax.tick_params(axis="x", length=0)


def search_charts() -> None:
    rows = [r for r in read("search_results.csv") if r["reachable"] == "True"]

    figure, axes = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
    for ax, costs in zip(axes, ("uniform", "weighted")):

        def expanded(size: int, name: str) -> float:
            return mean(
                int(r["expanded"])
                for r in rows
                if r["costs"] == costs
                and r["algorithm"] == name
                and int(r["size"]) == size
            )

        grouped_bars(ax, SIZES, list(ALGORITHMS), expanded, lambda y: f"{y:.0f}")
        ax.set_yscale("log")
        ax.set_xticks(range(len(SIZES)), [f"{s} x {s}" for s in SIZES])
        ax.set_title(f"{costs.capitalize()} costs")
    axes[0].set_ylabel("Expanded nodes, mean (log scale)")
    axes[0].legend(ncols=5, loc="upper left", bbox_to_anchor=(0, 1.22))
    save(figure, "search_expanded.png")

    densities = sorted({r["density"] for r in rows})
    figure, ax = plt.subplots(figsize=(7.5, 3.8))

    def ratio(density: str, name: str) -> float:
        return mean(
            float(r["cost_ratio"])
            for r in rows
            if r["costs"] == "weighted"
            and r["algorithm"] == name
            and r["density"] == density
        )

    grouped_bars(ax, densities, list(ALGORITHMS), ratio, lambda y: f"{y:.2f}")
    ax.set_yscale("log")
    ax.set_yticks([1, 2, 5, 10], ["1x", "2x", "5x", "10x"])
    ax.minorticks_off()
    ax.set_ylim(0.9, 18)
    ax.set_xticks(
        range(len(densities)), [f"{float(d):.0%} obstacles" for d in densities]
    )
    ax.set_ylabel("Route cost / optimal cost, mean (log scale)")
    ax.legend(ncols=5, loc="upper left", bbox_to_anchor=(0, 1.15))
    save(figure, "search_cost_ratio.png")


def csp_chart() -> None:
    rows = [r for r in read("csp_results.csv") if r["series"] == "tasks"]
    values = SERIES["tasks"]
    figure, axes = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
    for ax, expected in zip(axes, ("FEASIBLE", "INFEASIBLE")):
        for i, method in enumerate(METHODS):
            offset = (i - (len(METHODS) - 1) / 2) * 0.2
            for x, value in enumerate(values):
                group = [
                    r
                    for r in rows
                    if r["method"] == method
                    and r["value"] == str(value)
                    and r["expected"] == expected
                ]
                times = [float(r["time_ms"]) for r in group]
                fills = [
                    "white" if r["status"] == "TIMEOUT" else COLORS[i] for r in group
                ]
                ax.scatter(
                    [x + offset] * len(times), times, s=26, c=fills,
                    edgecolors=COLORS[i], linewidths=1.2, zorder=3,
                )
                middle = median(times)
                ax.plot(
                    [x + offset - 0.085, x + offset + 0.085], [middle] * 2,
                    color=INK, linewidth=1.5, zorder=4,
                )
        ax.axhline(TIME_LIMIT * 1000, color=MUTED, linewidth=1, linestyle=":")
        ax.set_yscale("log")
        ax.set_xticks(range(len(values)), [f"{v} tasks" for v in values])
        ax.tick_params(axis="x", length=0)
        ax.set_title(f"{expected.capitalize()} instances")
    axes[0].annotate(
        "time limit", (-0.4, TIME_LIMIT * 1000), (0, -11),
        textcoords="offset points", color=MUTED, fontsize=8,
    )
    axes[0].set_ylabel("Solving time, ms (log scale)")

    def dot(color: str, fill: str, label: str) -> Line2D:
        return Line2D(
            [], [], marker="o", linestyle="", label=label,
            markeredgecolor=color, markerfacecolor=fill,
        )

    handles = [dot(COLORS[i], COLORS[i], m) for i, m in enumerate(METHODS)]
    handles.append(dot(MUTED, "white", "timeout"))
    handles.append(Line2D([], [], color=INK, linewidth=1.5, label="median"))
    axes[0].legend(
        handles=handles, ncols=6, loc="upper left", bbox_to_anchor=(0, 1.22)
    )
    save(figure, "csp_time.png")


def maze_charts() -> None:
    rows = [r for r in read("maze_attachments.csv") if r["diagonal"] == "True"]
    kits = list(ATTACHMENTS)
    groups = [str(o) for o in OPENNESS]
    figure, axes = plt.subplots(1, 3, figsize=(13, 4.2), sharey=True)
    for ax, floor in zip(axes, FLOORS):

        def minutes(openness: str, kit: str) -> float:
            return mean(
                float(r["cost"])
                for r in rows
                if r["floor"] == floor and r["openness"] == openness
                and r["attachment"] == kit
            )  # fmt: skip

        def fastest(openness: str, kit: str) -> bool:
            return minutes(openness, kit) == min(minutes(openness, k) for k in kits)

        grouped_bars(ax, groups, kits, minutes, lambda y: f"{y:.0f}", fastest)
        ax.set_yscale("log")
        ax.set_xticks(range(len(groups)), [f"{float(o):.0%}" for o in groups])
        ax.set_xlabel("Walls removed")
        low, high = FLOORS[floor]
        ax.set_title(f"{floor.capitalize()} floor (weights {low}-{high})")
    axes[0].set_ylabel("Fastest route, mean minutes (log scale)")
    figure.text(
        0.99, 0.95, "Numbers: the fastest attachment of each group",
        ha="right", fontsize=8, color=MUTED,
    )  # fmt: skip
    axes[0].legend(
        [ATTACHMENTS[k].name for k in kits], ncols=5, loc="upper left",
        bbox_to_anchor=(0, 1.22),
    )  # fmt: skip
    save(figure, "maze_attachments.png")

    races = read("maze_races.csv")
    figure, ax = plt.subplots(figsize=(7.5, 3.8))

    def share(openness: str, kit: str) -> float:
        group = [
            r for r in races if r["openness"] == openness and r["attachment"] == kit
        ]
        return 100 * sum(r["longer_but_faster"] == "True" for r in group) / len(group)

    grouped_bars(ax, groups, kits, share, lambda y: f"{y:.0f}%")
    ax.set_xticks(
        range(len(groups)), [f"{float(o):.0%} walls removed" for o in groups]
    )
    ax.set_ylim(0, 100)
    ax.set_ylabel("Mazes where the fastest route is longer, %")
    ax.legend(
        [ATTACHMENTS[k].name for k in kits], ncols=5, loc="upper left",
        bbox_to_anchor=(0, 1.15),
    )  # fmt: skip
    save(figure, "maze_red_comet.png")


if __name__ == "__main__":
    search_charts()
    csp_chart()
    maze_charts()
