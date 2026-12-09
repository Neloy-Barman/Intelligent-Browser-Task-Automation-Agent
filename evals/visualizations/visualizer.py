from pathlib import Path

from evals.visualizations.chart import draw_chart
from evals.visualizations.loader import (
    build_combined_output_path,
    build_output_path,
    load_combined_visualization_data,
    load_visualization_data,
    resolve_runs_files,
)


def includes_folder(runs_source) -> bool:
    """Report whether the runs source contains a folder path."""
    sources = [runs_source]
    if not isinstance(runs_source, (str, Path)):
        sources = list(runs_source)
    return any(Path(source).is_dir() for source in sources)


def visualize_runs(runs_source, label_names=None):
    """Build and save the evaluation chart(s) for a runs source.

    Args:
        runs_source: A folder, a runs JSON path, or a list of those. A folder
            expands to its direct chunk JSONs (aggregate skipped) and produces
            one collective chart. A single JSON file produces a chart for only
            that file. Two or more JSON files produce one collective chart.
        label_names: Optional custom naming mapping passed to the chart.
            Supports a flat `{stored_label: display_label}` dict, a nested
            `{evaluator_name: {stored_label: display_label}}` dict, a
            reserved `"evaluator_names": {evaluator_name: display_name}` dict
            for evaluator/group names, a reserved
            `"tile_labels": {evaluator_name: stored_label}` dict selecting
            which level the top percentage tile highlights, and a reserved
            `"header": {"title": ..., "subtitle": ...}` dict for the top-left
            header (with optional `{experiment}` / `{total}` placeholders).
            When omitted, the stored names are prettified as before, tiles use
            the first label, and the default header is used.

    Returns:
        The list of chart output paths (always one path).
    """
    runs_files = resolve_runs_files(runs_source)
    if not runs_files:
        raise ValueError("No JSON files found in the given runs source.")

    if len(runs_files) == 1 and not includes_folder(runs_source):
        data = load_visualization_data(runs_files[0])
        output_path = build_output_path(runs_files[0])
    else:
        data = load_combined_visualization_data(runs_files)
        output_path = build_combined_output_path(runs_files)

    draw_chart(data, output_path, label_names=label_names)
    return [output_path]
