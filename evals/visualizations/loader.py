# Helpers for loading and aggregating evaluation results for visualization.

import json
import re
from pathlib import Path

ERRORS_KEY = "errors"


def load_runs(runs_file):
    """Load a runs JSON file, accepting a single entry or a list of entries."""
    with open(runs_file, "r", encoding="utf-8") as file:
        data = json.load(file)
    return data if isinstance(data, list) else [data]


def slugify(value):
    """Convert a name into a lowercase file-safe slug."""
    slug = re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")
    return slug or "visualization"


def build_output_path(runs_file, experiment_name):
    """Return the chart path inside the results/visualizations folder."""
    results_dir = Path(runs_file).resolve().parent
    output_dir = results_dir / "visualizations"
    return output_dir / f"{slugify(experiment_name)}_bar_chart.png"


def get_experiment_name(entries, runs_file):
    """Return the dataset name, falling back to the JSON file name."""
    for entry in entries:
        name = entry.get("dataset_name")
        if name:
            return name
    for entry in entries:
        name = entry.get("experiment_name")
        if name:
            return name.split(" (")[0]
    return Path(runs_file).stem


def as_count(value):
    """Return an integer count for a stored value."""
    if isinstance(value, bool):
        return 0
    if isinstance(value, int):
        return value
    return 0


def count_errors(value):
    """Return how many errors were recorded for an evaluator payload."""
    if isinstance(value, list):
        return len(value)
    return as_count(value)


def aggregate_evaluations(entries):
    """Aggregate per-evaluator label counts across all experiment chunks."""
    evaluator_counts = {}
    total_samples = 0

    for entry in entries:
        total_samples += as_count(entry.get("total_samples"))
        evaluations = entry.get("evaluation", [])
        if isinstance(evaluations, dict):
            evaluations = [evaluations]
        for evaluation in evaluations:
            for evaluator_name, payload in evaluation.items():
                if not isinstance(payload, dict):
                    continue
                counts = evaluator_counts.setdefault(evaluator_name, {})
                for key, value in payload.items():
                    if key == ERRORS_KEY:
                        errors = count_errors(value)
                        counts[key] = counts.get(key, 0) + errors
                    else:
                        counts[key] = counts.get(key, 0) + as_count(value)

    evaluators = []
    for evaluator_name, counts in evaluator_counts.items():
        labels = sorted(
            (label, count)
            for label, count in counts.items()
            if label != ERRORS_KEY
        )
        evaluators.append(
            {
                "name": evaluator_name,
                "labels": labels,
                "errors": counts.get(ERRORS_KEY, 0),
            }
        )

    return {
        "total_samples": total_samples,
        "evaluators": evaluators,
    }


def load_visualization_data(runs_file):
    """Load a runs JSON file and return the aggregated chart data."""
    entries = load_runs(runs_file)
    data = {
        "experiment_name": get_experiment_name(entries, runs_file),
        **aggregate_evaluations(entries),
    }
    if not data["evaluators"]:
        raise ValueError(f"No evaluations found in {runs_file}.")
    if data["total_samples"] <= 0:
        raise ValueError(f"No total samples found in {runs_file}.")
    return data
