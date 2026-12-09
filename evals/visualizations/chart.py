# Chart rendering for evaluation results built from matplotlib primitives.

import itertools
import math
from functools import lru_cache
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import to_hex, to_rgb
from matplotlib.patches import FancyBboxPatch, Patch
from matplotlib.textpath import TextPath

SURFACE, INK, SEC = "#191919", "#efefef", "#9c9c9c"
GRID, BASE, RING = "#303030", "#474747", "#3a3a3a"
HUES = ["#338ced", "#00a888", "#e0a43a", "#c65bd6", "#e05a5a", "#5ec8e5"]

BAR_WIDTH = 0.62
RADIUS_PX = 16
MAX_LEGEND_COLUMNS = 4
LEGEND_ROW_HEIGHT = 0.04
TICK_FONT_SIZE = 14
TICK_FONT_SIZES = (14, 13.5, 13, 12.5, 12, 11.5, 11)
TICK_LABEL_SPACING = 0.95
HEADER_LEFT = 0.06
HEADER_RIGHT = 0.56
TILE_LEFT = 0.58
TILE_RIGHT = 0.96
TILE_COLUMN_PADDING = 0.012
TILE_PERCENTAGE_Y = 0.928
TILE_PERCENTAGE_FONT_SIZE = 38
TILE_CAPTION_TOP = 0.89
TILE_CAPTION_FONT_SIZE = 12.5
TILE_CAPTION_LINE_HEIGHT = 0.024
TILE_CAPTION_GLYPH_HEIGHT = 0.023
TILE_CAPTION_MAX_LINES = 2
TILE_DOT_FONT_SIZE = 11
TILE_DOT_GAP_PX = 20
TITLE_TOP = 0.95
TITLE_LINE_HEIGHT = 0.052
TITLE_GLYPH_HEIGHT = 0.044
TITLE_MAX_LINES = 2
SUBTITLE_GAP = 0.008
SUBTITLE_LINE_HEIGHT = 0.027
SUBTITLE_GLYPH_HEIGHT = 0.024
SUBTITLE_MAX_LINES = 2
LEGEND_GAP = 0.03  # was 0.1
LEGEND_AXES_GAP = 0.025
AXES_BOTTOM = 0.195


@lru_cache(maxsize=None)
def text_width_px(text, fontsize, dpi):
    """Return the rendered width of a text run in pixels."""
    extent = TextPath((0, 0), text, size=fontsize).get_extents()
    return extent.width * dpi / 72.0


def wrap_label(label, max_width_px, fontsize, dpi):
    """Split a label into two balanced lines when it exceeds the width.

    A single-line label is returned untouched. Otherwise the split point that
    keeps the wider line as narrow as possible is used, preferring spaces and
    falling back to an even character split for single words.
    """
    if text_width_px(label, fontsize, dpi) <= max_width_px:
        return label

    candidates = []
    for index, character in enumerate(label):
        if character == " ":
            first, second = label[:index].rstrip(), label[index:].lstrip()
            if first and second:
                candidates.append((first, second))
    if not candidates:
        candidates = [(label[:index], label[index:]) for index in range(1, len(label))]

    best_pair, best_width = candidates[0], None
    for first, second in candidates:
        width = max(
            text_width_px(first, fontsize, dpi),
            text_width_px(second, fontsize, dpi),
        )
        if best_width is None or width < best_width:
            best_pair, best_width = (first, second), width
    return f"{best_pair[0]}\n{best_pair[1]}"


def split_word(word, max_width_px, fontsize, dpi, max_lines):
    """Split a single long word into balanced chunks within max_lines."""
    for line_count in range(2, max_lines + 1):
        size = math.ceil(len(word) / line_count)
        chunks = [word[index : index + size] for index in range(0, len(word), size)]
        if (
            len(chunks) <= max_lines
            and max(text_width_px(chunk, fontsize, dpi) for chunk in chunks)
            <= max_width_px
        ):
            return chunks
    size = math.ceil(len(word) / max_lines)
    return [word[index : index + size] for index in range(0, len(word), size)]


def wrap_text(text, max_width_px, fontsize, dpi, max_lines=2):
    """Wrap text into balanced lines that fit max_width_px.

    Lines are built from whole words when possible, preferring the fewest
    lines that fit; otherwise the widest line is minimised. A single word that
    cannot fit is split by characters.
    """
    text = " ".join(text.split())
    if not text:
        return [""]
    if text_width_px(text, fontsize, dpi) <= max_width_px:
        return [text]

    words = text.split(" ")
    if len(words) == 1:
        return split_word(words[0], max_width_px, fontsize, dpi, max_lines)

    # Greedy fill: keep adding words to the current line while it fits, then
    # start the next line with whatever does not fit.
    lines, current = [], ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if not current or text_width_px(candidate, fontsize, dpi) <= max_width_px:
            current = candidate
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)

    if len(lines) <= max_lines:
        return lines

    candidates = []
    for line_count in range(2, min(max_lines, len(words)) + 1):
        for cuts in itertools.combinations(range(1, len(words)), line_count - 1):
            bounds = [0, *cuts, len(words)]
            lines = [
                " ".join(words[bounds[index] : bounds[index + 1]])
                for index in range(line_count)
            ]
            widths = [text_width_px(line, fontsize, dpi) for line in lines]
            candidates.append((max(widths), line_count, lines))

    fitting = [candidate for candidate in candidates if candidate[0] <= max_width_px]
    if fitting:
        return min(fitting, key=lambda candidate: candidate[1])[2]
    return min(candidates, key=lambda candidate: candidate[0])[2]


def label_fits(label, max_width_px, fontsize, dpi):
    """Report whether a label fits its slot without splitting a single word."""
    if " " not in label:
        return text_width_px(label, fontsize, dpi) <= max_width_px
    lines = wrap_label(label, max_width_px, fontsize, dpi).split("\n")
    return all(text_width_px(line, fontsize, dpi) <= max_width_px for line in lines)


def wrap_tick_labels(ax, tick_x, tick_labels):
    """Wrap x-axis labels so neighbouring ticks cannot overlap.

    Returns the wrapped labels and the font size that lets every label fit its
    slot, so single words are never split down the middle.
    """
    figure = ax.figure
    dpi = figure.dpi
    position = ax.get_position()
    axes_px = position.width * figure.get_size_inches()[0] * dpi
    x_min, x_max = ax.get_xlim()
    px_per_unit = axes_px / (x_max - x_min)

    available = []
    for index, x in enumerate(tick_x):
        gaps = []
        if index > 0:
            gaps.append(x - tick_x[index - 1])
        if index < len(tick_x) - 1:
            gaps.append(tick_x[index + 1] - x)
        spacing = min(gaps) if gaps else 1.0
        available.append(spacing * px_per_unit * TICK_LABEL_SPACING)

    font_size = next(
        (
            size
            for size in TICK_FONT_SIZES
            if all(
                label_fits(label, width, size, dpi)
                for label, width in zip(tick_labels, available)
            )
        ),
        TICK_FONT_SIZES[-1],
    )

    wrapped = [
        wrap_label(label, width, font_size, dpi)
        for label, width in zip(tick_labels, available)
    ]
    return wrapped, font_size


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


EVALUATOR_NAMES_KEY = "evaluator_names"
TILE_LABELS_KEY = "tile_labels"
HEADER_KEY = "header"


def resolve_evaluator_name(evaluator_name, label_names=None):
    """Return the display name for an evaluator, honouring custom names.

    Custom names live under the reserved `evaluator_names` key of
    `label_names` as `{evaluator_name: display_name}`. When absent, the
    stored evaluator name is prettified.
    """
    if label_names:
        overrides = label_names.get(EVALUATOR_NAMES_KEY)
        if isinstance(overrides, dict) and evaluator_name in overrides:
            return str(overrides[evaluator_name])
    return pretty_label(evaluator_name)


def resolve_label(label, evaluator_name, label_names=None):
    """Return the display label, honouring an optional custom mapping.

    `label_names` may be flat (`{stored_label: display_label}`) or nested by
    evaluator (`{evaluator_name: {stored_label: display_label}}`). Nested
    entries take precedence, then the flat entry, then the default pretty label.
    """
    if label_names:
        overrides = label_names.get(evaluator_name)
        if isinstance(overrides, dict) and label in overrides:
            return str(overrides[label])
        flat = label_names.get(label)
        if isinstance(flat, str):
            return flat
    return pretty_label(label)


def build_groups(data, label_names=None):
    """Build chart groups from aggregated evaluator data."""
    groups = []
    for index, evaluator in enumerate(data["evaluators"]):
        hue = HUES[index % len(HUES)]
        labels = evaluator["labels"]
        bars = [
            (
                resolve_label(label, evaluator["name"], label_names),
                count,
                label_shade(hue, i, len(labels)),
            )
            for i, (label, count) in enumerate(labels)
        ]
        bars.append(
            (
                resolve_label("errors", evaluator["name"], label_names),
                evaluator["errors"],
                error_shade(hue),
            )
        )
        groups.append(
            {
                "title": resolve_evaluator_name(evaluator["name"], label_names).upper(),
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
    wrapped_labels, tick_font_size = wrap_tick_labels(ax, tick_x, tick_labels)
    ax.set_xticklabels(wrapped_labels)
    ax.set_yticks(build_y_ticks(total))
    ax.yaxis.set_major_formatter(lambda value, _: f"{value:g}")
    ax.tick_params(axis="x", length=0, labelsize=tick_font_size, labelcolor=INK, pad=8)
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
            [-0.175, -0.175],
            transform=axis_transform,
            color=BASE,
            linewidth=1.2,
            solid_capstyle="round",
            clip_on=False,
        )
        ax.text(
            (start + end) / 2,
            -0.21,
            group["title"],
            transform=axis_transform,
            ha="center",
            va="top",
            fontsize=13,
            weight="bold",
            color=SEC,
        )


def draw_legend(fig, groups, top):
    """Draw a left-aligned horizontal legend, four entries per row."""
    handles = [
        Patch(facecolor=group["hue"], label=pretty_label(group["title"]))
        for group in groups
    ]
    rows = [
        handles[index : index + MAX_LEGEND_COLUMNS]
        for index in range(0, len(handles), MAX_LEGEND_COLUMNS)
    ]
    for row_index, row in enumerate(rows):
        fig.legend(
            handles=row,
            loc="upper left",
            bbox_to_anchor=(0.06, top - row_index * LEGEND_ROW_HEIGHT),
            ncol=len(row),
            frameon=False,
            fontsize=12.5,
            labelcolor=SEC,
            handlelength=1.0,
            handleheight=1.0,
            columnspacing=1.6,
            handletextpad=0.5,
            borderaxespad=0,
        )


def replace_header_tokens(text, experiment, total):
    """Replace `{experiment}` and `{total}` placeholders in header text."""
    return text.replace("{experiment}", str(experiment)).replace("{total}", str(total))


def resolve_header(data, label_names=None):
    """Return the (title, subtitle) shown above the chart.

    The reserved `"header": {"title": ..., "subtitle": ...}` entry overrides
    either line. Both accept `{experiment}` and `{total}` placeholders; when
    absent, the default title and subtitle are used.
    """
    experiment = data["experiment_name"]
    total = data["total_samples"]
    title = "Browser agent evaluation"
    subtitle = f"{experiment} · {total} test cases"

    if label_names:
        overrides = label_names.get(HEADER_KEY)
        if isinstance(overrides, dict):
            custom_title = overrides.get("title")
            if isinstance(custom_title, str):
                title = replace_header_tokens(custom_title, experiment, total)
            custom_subtitle = overrides.get("subtitle")
            if isinstance(custom_subtitle, str):
                subtitle = replace_header_tokens(custom_subtitle, experiment, total)
    return title, subtitle


def build_header_layout(fig, title, subtitle):
    """Wrap the header text and return its lines plus their vertical span."""
    dpi = fig.dpi
    max_width_px = (HEADER_RIGHT - HEADER_LEFT) * fig.get_size_inches()[0] * dpi
    title_lines = wrap_text(title, max_width_px, 24, dpi, max_lines=TITLE_MAX_LINES)
    subtitle_lines = wrap_text(
        subtitle, max_width_px, 13, dpi, max_lines=SUBTITLE_MAX_LINES
    )
    subtitle_top = (
        TITLE_TOP
        - (len(title_lines) - 1) * TITLE_LINE_HEIGHT
        - TITLE_GLYPH_HEIGHT
        - SUBTITLE_GAP
    )
    subtitle_bottom = (
        subtitle_top
        - (len(subtitle_lines) - 1) * SUBTITLE_LINE_HEIGHT
        - SUBTITLE_GLYPH_HEIGHT
    )
    return title_lines, subtitle_lines, subtitle_top, subtitle_bottom


def draw_header(fig, title_lines, subtitle_lines, subtitle_top):
    """Draw the wrapped title and subtitle above the chart."""
    y = TITLE_TOP
    for line in title_lines:
        fig.text(
            HEADER_LEFT,
            y,
            line,
            fontsize=24,
            weight="bold",
            color=INK,
            va="top",
        )
        y -= TITLE_LINE_HEIGHT

    for line in subtitle_lines:
        fig.text(
            HEADER_LEFT,
            subtitle_top,
            line,
            fontsize=13,
            color=SEC,
            va="top",
        )
        subtitle_top -= SUBTITLE_LINE_HEIGHT


def select_tile_label(evaluator, label_names=None):
    """Return the (stored_label, count) shown in an evaluator's top tile.

    By default the first (alphabetically sorted) label is used. The reserved
    `"tile_labels": {evaluator_name: stored_label}` entry selects another
    level; the value may be the stored label or its resolved display label.
    """
    labels = evaluator["labels"]
    if not labels:
        return "n/a", 0

    requested = None
    if label_names:
        overrides = label_names.get(TILE_LABELS_KEY)
        if isinstance(overrides, dict):
            requested = overrides.get(evaluator["name"])
    if requested is None:
        return labels[0]

    for stored_label, count in labels:
        if requested == stored_label:
            return stored_label, count
    for stored_label, count in labels:
        display = resolve_label(stored_label, evaluator["name"], label_names)
        if requested == display:
            return stored_label, count

    valid = [stored_label for stored_label, _ in labels]
    raise ValueError(
        f"Unknown tile label {requested!r} for evaluator "
        f"{evaluator['name']!r}; use one of {valid}."
    )


def build_tile_layout(fig, data, groups, label_names=None):
    """Build centered tiles with wrapped captions and return the layout."""
    evaluators = data["evaluators"]
    dpi = fig.dpi
    figure_width_px = fig.get_size_inches()[0] * dpi
    dot_width_px = text_width_px("●", TILE_DOT_FONT_SIZE, dpi)
    if not evaluators:
        return [], figure_width_px, dot_width_px, TILE_CAPTION_TOP

    total = data["total_samples"]
    column_width = (TILE_RIGHT - TILE_LEFT) / len(evaluators)
    padding_px = TILE_COLUMN_PADDING * figure_width_px
    text_width = (
        column_width * figure_width_px - 2 * padding_px - dot_width_px - TILE_DOT_GAP_PX
    )

    tiles = []
    for index, (evaluator, group) in enumerate(zip(evaluators, groups)):
        label, value = select_tile_label(evaluator, label_names)
        caption = resolve_label(label, evaluator["name"], label_names)
        tiles.append(
            {
                "center": TILE_LEFT + column_width * (index + 0.5),
                "hue": group["hue"],
                "percentage": f"{value / total:.0%}",
                "lines": wrap_text(
                    caption,
                    text_width,
                    TILE_CAPTION_FONT_SIZE,
                    dpi,
                    max_lines=TILE_CAPTION_MAX_LINES,
                ),
            }
        )

    line_count = max(len(tile["lines"]) for tile in tiles)
    tiles_bottom = (
        TILE_CAPTION_TOP
        - (line_count - 1) * TILE_CAPTION_LINE_HEIGHT
        - TILE_CAPTION_GLYPH_HEIGHT
    )
    return tiles, figure_width_px, dot_width_px, tiles_bottom


def draw_tiles(fig, tiles, figure_width_px, dot_width_px):
    """Draw the percentage tiles below the header."""
    for tile in tiles:
        fig.text(
            tile["center"],
            TILE_PERCENTAGE_Y,
            tile["percentage"],
            fontsize=TILE_PERCENTAGE_FONT_SIZE,
            weight="bold",
            color=INK,
            ha="center",
            va="center",
        )

        line_widths = [
            text_width_px(line, TILE_CAPTION_FONT_SIZE, fig.dpi)
            for line in tile["lines"]
        ]
        block_width_px = dot_width_px + TILE_DOT_GAP_PX + max(line_widths)
        block_left = tile["center"] - block_width_px / figure_width_px / 2
        text_left = block_left + (dot_width_px + TILE_DOT_GAP_PX) / figure_width_px

        fig.text(
            block_left,
            TILE_CAPTION_TOP - TILE_CAPTION_LINE_HEIGHT / 2,
            "●",
            fontsize=TILE_DOT_FONT_SIZE,
            color=tile["hue"],
            ha="left",
            va="center",
        )
        for line_index, line in enumerate(tile["lines"]):
            fig.text(
                text_left,
                TILE_CAPTION_TOP - line_index * TILE_CAPTION_LINE_HEIGHT,
                line,
                fontsize=TILE_CAPTION_FONT_SIZE,
                color=SEC,
                ha="left",
                va="top",
            )


def draw_chart(data, output_path, label_names=None):
    """Render the evaluation bar chart and save it to output_path.

    Args:
        data: Aggregated chart data (experiment name, samples, evaluators).
        output_path: Destination PNG path.
        label_names: Optional custom naming mapping. Supports:
            - flat `{stored_label: display_label}`,
            - nested `{evaluator_name: {stored_label: display_label}}`,
            - reserved `"evaluator_names": {evaluator_name: display_name}`,
            - reserved `"tile_labels": {evaluator_name: stored_label}`,
            - reserved `"header": {"title": ..., "subtitle": ...}` with
              optional `{experiment}` / `{total}` placeholders.
            When omitted, the stored names are prettified as before, each
            tile highlights the first label of its evaluator, and the default
            header is used.
    """
    total = data["total_samples"]
    groups = build_groups(data, label_names)
    title, subtitle = resolve_header(data, label_names)

    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["font.sans-serif"] = [
        "Inter",
        "Helvetica Neue",
        "Arial",
        "DejaVu Sans",
    ]

    width, height = 11, 7.6
    fig = plt.figure(figsize=(width, height), dpi=200)
    fig.patch.set_alpha(0)
    draw_card(fig, width, height)

    title_lines, subtitle_lines, subtitle_top, subtitle_bottom = build_header_layout(
        fig, title, subtitle
    )
    tiles, figure_width_px, dot_width_px, tiles_bottom = build_tile_layout(
        fig, data, groups, label_names
    )

    block_bottom = min(subtitle_bottom, tiles_bottom)
    legend_top = block_bottom - LEGEND_GAP
    legend_rows = math.ceil(len(groups) / MAX_LEGEND_COLUMNS)
    axes_top = (
        legend_top - max(legend_rows - 1, 0) * LEGEND_ROW_HEIGHT - LEGEND_AXES_GAP
    )
    axes_height = max(axes_top - AXES_BOTTOM, 0.3)

    positions = compute_positions(groups)
    x_last = positions[-1][-1]

    ax = fig.add_axes([0.10, AXES_BOTTOM, 0.84, axes_height])
    ax.set_facecolor("none")
    ax.set_xlim(-0.7, x_last + 0.7)
    ax.set_ylim(0, total * 1.18)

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
    draw_legend(fig, groups, legend_top)
    draw_header(fig, title_lines, subtitle_lines, subtitle_top)
    draw_tiles(fig, tiles, figure_width_px, dot_width_px)

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=200, transparent=True)
    plt.close(fig)
    return output_path
