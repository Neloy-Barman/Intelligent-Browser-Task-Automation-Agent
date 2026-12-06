# Shared experiment utilities reused across evals/experiments runners.

import json
import os


def prepare_splits(split_numbers) -> list:
    """Convert split numbers (e.g. [1, 2, 3]) into split names
    (e.g. ['split1', 'split2', 'split3'])."""
    return [f"split{number}" for number in split_numbers]


def build_experiment_name(dataset_name: str, splits) -> str:
    """Build the experiment name from the dataset name and selected splits."""
    split_label = ", ".join(splits) if splits else "Complete Data"
    return f"{dataset_name} ({split_label})"


def format_time_taken(seconds: float) -> str:
    """Format a duration in seconds as 'X minutes Y seconds'."""
    minutes = int(seconds // 60)
    secs = int(round(seconds % 60))
    return f"{minutes} minutes {secs} seconds"


def build_runs_file_path(dataset_name: str, results_dir="evals/results") -> str:
    """Build the path for a runs JSON file from a dataset name."""
    return os.path.join(
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")),
        results_dir,
        f"{dataset_name.replace(' ', '_')}_runs.json",
    )


def load_runs(runs_file):
    """Load existing experiment runs from a JSON file."""
    if os.path.exists(runs_file):
        try:
            with open(runs_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                return data
        except Exception as error:
            print(f"Warning: failed to load runs from {runs_file}: {error}")
    return []


def save_runs(runs_file, runs):
    """Save experiment runs to a JSON file."""
    with open(runs_file, "w", encoding="utf-8") as f:
        json.dump(runs, f, indent=2, default=str)
