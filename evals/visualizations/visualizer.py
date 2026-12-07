from evals.visualizations.chart import draw_chart
from evals.visualizations.loader import (
    build_output_path,
    load_visualization_data,
    resolve_runs_files,
)


def visualize_runs(runs_source):
    """Build and save the evaluation charts for a runs source.

    Args:
        runs_source: A folder, a runs JSON path, or a list of those. A folder
            expands to its direct chunk JSONs and skips the aggregate
            <dataset>.json.

    Returns:
        The list of chart output paths, one per evaluated runs JSON.
    """
    runs_files = resolve_runs_files(runs_source)
    output_paths = []

    for runs_file in runs_files:
        data = load_visualization_data(runs_file)
        output_path = build_output_path(runs_file)
        draw_chart(data, output_path)
        output_paths.append(output_path)

    return output_paths
