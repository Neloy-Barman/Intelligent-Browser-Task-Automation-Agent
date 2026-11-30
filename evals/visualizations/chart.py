# Chart rendering for evaluation results built from matplotlib primitives.

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import to_hex, to_rgb
from matplotlib.patches import FancyBboxPatch, Patch

SURFACE, INK, SEC = "#191919", "#efefef", "#9c9c9c"
GRID, BASE, RING = "#303030", "#474747", "#3a3a3a"
HUES = ["#338ced", "#00a888", "#e0a43a", "#c65bd6", "#e05a5a", "#5ec8e5"]

BAR_WIDTH = 0.62
RADIUS_PX = 16


def mix(hex_a, hex_b, t):
    """Blend color a toward color b by t (0 = a, 1 = b)."""
    a, b = np.array(to_rgb(hex_a)), np.array(to_rgb(hex_b))
    return to_hex(a * (1 - t) + b * t)


def label_shade(hue, index, label_count):
    """Return a shade for a label: the first label is the solid hue."""
    if index == 0 or label_count <= 1:
        return hue
    return mix(hue, SURFACE, 0.55 * index / (label_count - 1))


def error_shade(hue):
    """Return the light shade used for evaluator errors."""
    return mix(hue, "#ffffff", 0.45)


def pretty_label(label):
    """Turn a stored label key into a display label."""
    return label.replace("_", " ").title()


def build_groups(data):
    """Build chart groups from aggregated evaluator data."""
    groups = []
    for index, evaluator in enumerate(data["evaluators"]):
        hue = HUES[index % len(HUES)]
        labels = evaluator["labels"]
        bars = [
            (pretty_label(label), count, label_shade(hue, i, len(labels)))
            for i, (label, count) in enumerate(labels)
        ]
        bars.append(("Errors", evaluator["errors"], error_shade(hue)))
        groups.append(
            {
                "title": pretty_label(evaluator["name"]).upper(),
                "hue": hue,
                "bars": bars,
            }
        )
    return groups


def compute_positions(groups):
    """Return bar x positions for each group, with a gap between groups."""
    positions, x = [], 0.0
    for group in groups:
        xs = [x + j for j in range(len(group["bars"]))]
        positions.append(xs)
        x = xs[-1] + 1.4
    return positions


def build_y_ticks(total):
    """Return integer y ticks from 0 to total with at most six steps."""
    ticks = np.linspace(0, total, 6)
    return sorted({int(round(tick)) for tick in ticks})


def draw_card(fig, width, height):
    """Draw the rounded dark card that sits behind the chart."""
    fig.add_artist(
        FancyBboxPatch(
            (0.012, 0.018),
            0.976,
            0.964,
            boxstyle="round,pad=0,rounding_size=0.03",
            mutation_aspect=width / height,
            transform=fig.transFigure,
            facecolor=SURFACE,
            edgecolor=RING,
            linewidth=1.2,
            zorder=-1,
        )
    )


def draw_bars(ax, groups, positions, total, radius, aspect, rx, ppy):
    """Draw the bars and their value labels."""
    tick_x, tick_labels = [], []
    for group, xs in zip(groups, positions):
        for (label, value, color), xi in zip(group["bars"], xs):
            ax.add_patch(
                FancyBboxPatch(
                    (xi - BAR_WIDTH / 2, -3 * radius / ppy),
                    BAR_WIDTH,
                    value + 3 * radius / ppy,
                    boxstyle=f"round,pad=0,rounding_size={rx}",
                    mutation_aspect=aspect,
                    facecolor=color,
                    edgecolor="none",
                    zorder=3,
                )
            )
            ax.text(
                xi,
                value + total * 0.025,
                f"{value}",
                ha="center",
                va="bottom",
                fontsize=19,
                weight="bold",
                color=INK,
                zorder=4,
            )
            tick_x.append(xi)
            tick_labels.append(label)
    return tick_x, tick_labels


def style_axes(ax, tick_x, tick_labels, total):
    """Apply axes styling: ticks, grid, spines and y label."""
    ax.set_xticks(tick_x)
    ax.set_xticklabels(tick_labels)
    ax.set_yticks(build_y_ticks(total))
    ax.yaxis.set_major_formatter(lambda value, _: f"{value:g}")
    ax.tick_params(axis="x", length=0, labelsize=14, labelcolor=INK, pad=10)
    ax.tick_params(axis="y", length=0, labelsize=11, labelcolor=SEC, pad=8)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color=GRID, linewidth=1)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(BASE)
    ax.set_ylabel(
        f"Test cases (of {total})",
        fontsize=11.5,
        color=SEC,
        labelpad=10,
    )


def draw_group_headings(ax, groups, positions):
    """Draw the underlined group headings under the x axis."""
    axis_transform = ax.get_xaxis_transform()
    for group, xs in zip(groups, positions):
        start, end = xs[0], xs[-1]
        ax.plot(
            [start - 0.4, end + 0.4],
            [-0.13, -0.13],
            transform=axis_transform,
            color=BASE,
            linewidth=1.2,
            solid_capstyle="round",
            clip_on=False,
        )
        ax.text(
            (start + end) / 2,
            -0.165,
            group["title"],
            transform=axis_transform,
            ha="center",
            va="top",
            fontsize=13,
            weight="bold",
            color=SEC,
        )


def draw_legend(ax, groups, experiment):
    """Draw the evaluator hue legend."""
    handles = [
        Patch(facecolor=group["hue"], label=pretty_label(group["title"]))
        for group in groups
    ]
    legend = ax.legend(
        handles=handles,
        title=experiment,
        alignment="left",
        loc="upper right",
        frameon=True,
        facecolor=SURFACE,
        edgecolor="none",
        framealpha=1,
        fontsize=12.5,
        title_fontsize=13,
        labelcolor=SEC,
        handlelength=1.0,
        handleheight=1.0,
        borderaxespad=0,
    )
    legend.get_title().set_color(INK)
    legend.get_title().set_weight("bold")


def draw_header(fig, experiment, total):
    """Draw the title and subtitle above the chart."""
    fig.text(
        0.06,
        0.905,
        "Browser agent evaluation",
        fontsize=24,
        weight="bold",
        color=INK,
        va="center",
    )
    fig.text(
        0.06,
        0.845,
        f"{experiment} · {total} test cases",
        fontsize=13,
        color=SEC,
        va="center",
    )


def draw_tiles(fig, data, groups):
    """Draw one percentage tile per evaluator, using its first label."""
    evaluators = data["evaluators"]
    if not evaluators:
        return
    total = data["total_samples"]
    tile_xs = np.linspace(0.60, 0.84, len(evaluators))
    for xpos, evaluator, group in zip(tile_xs, evaluators, groups):
        if evaluator["labels"]:
            label, value = evaluator["labels"][0]
        else:
            label, value = "n/a", 0
        fig.text(
            xpos,
            0.905,
            f"{value / total:.0%}",
            fontsize=40,
            weight="bold",
            color=INK,
            va="center",
        )
        fig.text(
            xpos,
            0.835,
            "●",
            fontsize=11,
            color=group["hue"],
            va="center",
        )
        fig.text(
            xpos + 0.024,
            0.835,
            pretty_label(label),
            fontsize=13,
            color=SEC,
            va="center",
        )


def draw_chart(data, output_path):
    """Render the evaluation bar chart and save it to output_path."""
    total = data["total_samples"]
    experiment = data["experiment_name"]
    groups = build_groups(data)

    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["font.sans-serif"] = [
        "Inter",
        "Helvetica Neue",
        "Arial",
        "DejaVu Sans",
    ]

    width, height = 10, 6.8
    fig = plt.figure(figsize=(width, height), dpi=200)
    fig.patch.set_alpha(0)
    draw_card(fig, width, height)

    positions = compute_positions(groups)
    x_last = positions[-1][-1]

    ax = fig.add_axes([0.10, 0.17, 0.84, 0.56])
    ax.set_facecolor("none")
    ax.set_xlim(-0.7, x_last + 0.7)
    ax.set_ylim(0, total * 1.3)

    # Pixel scale so bar corners stay round on both axes.
    p0 = ax.transData.transform((0, 0))
    p1 = ax.transData.transform((1, 1))
    ppx, ppy = p1[0] - p0[0], p1[1] - p0[1]
    radius = RADIUS_PX
    rx, aspect = radius / ppx, ppx / ppy

    tick_x, tick_labels = draw_bars(
        ax, groups, positions, total, radius, aspect, rx, ppy
    )
    style_axes(ax, tick_x, tick_labels, total)
    draw_group_headings(ax, groups, positions)
    draw_legend(ax, groups, experiment)
    draw_header(fig, experiment, total)
    draw_tiles(fig, data, groups)

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=200, transparent=True)
    plt.close(fig)
    return output_path
