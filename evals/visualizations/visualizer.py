from evals.visualizations.chart import draw_chart
from evals.visualizations.loader import (
    build_output_path,
    load_visualization_data,
)


def visualize_runs(runs_file):
    """Build and save the evaluation chart for a runs JSON file."""
    data = load_visualization_data(runs_file)
    output_path = build_output_path(runs_file, data["experiment_name"])
    return draw_chart(data, output_path)
