# Helpers for loading and aggregating evaluation results for visualization.

import json
import os
import re
from pathlib import Path

from evals.experiments.utils import resolve_runs_files

ERRORS_KEY = "errors"


def load_runs(runs_file):
    """Load a runs JSON file, accepting a single entry or a list of entries."""
    with open(runs_file, "r", encoding="utf-8") as file:
        data = json.load(file)
    return data if isinstance(data, list) else [data]


def sanitize_file_stem(value):
    """Convert a file stem into an underscore-separated name, keeping case."""
    stem = re.sub(r"[^A-Za-z0-9]+", "_", value).strip("_")
    return stem or "visualization"


def build_output_path(runs_file):
    """Return the chart path inside the runs file's visualizations folder.

    The chart is named after the runs JSON file, so every JSON in a folder gets
    its own chart instead of overwriting the others.
    """
    runs_path = Path(runs_file).resolve()
    output_dir = runs_path.parent / "visualizations"
    return output_dir / f"{sanitize_file_stem(runs_path.stem)}_bar_chart.png"


def build_combined_output_path(runs_files):
    """Return the collective chart path for several runs JSON files.

    Files in the same folder share one collective chart named after that folder.
    Files from different folders use their joined stems. The chart is written to
    the shared folder's `visualizations/` directory.
    """
    paths = [Path(runs_file).resolve() for runs_file in runs_files]
    parents = {path.parent for path in paths}
    if len(parents) == 1:
        output_dir = next(iter(parents))
        name = output_dir.name
    else:
        output_dir = Path(
            os.path.commonpath([str(path.parent) for path in paths])
        )
        name = "_".join(path.stem for path in paths)
    return output_dir / "visualizations" / f"{sanitize_file_stem(name)}_bar_chart.png"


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


def build_visualization_data(entries, fallback):
    """Aggregate loaded runs entries into chart data, raising when it is empty."""
    data = {
        "experiment_name": get_experiment_name(entries, fallback),
        **aggregate_evaluations(entries),
    }
    if not data["evaluators"]:
        raise ValueError("No evaluations found in the given runs source.")
    if data["total_samples"] <= 0:
        raise ValueError("No total samples found in the given runs source.")
    return data


def load_visualization_data(runs_file):
    """Load one runs JSON file and return the aggregated chart data."""
    return build_visualization_data(load_runs(runs_file), runs_file)


def load_combined_visualization_data(runs_files):
    """Load several runs JSON files and aggregate them into one chart's data."""
    entries = []
    for runs_file in runs_files:
        entries.extend(load_runs(runs_file))
    return build_visualization_data(entries, runs_files[0])
