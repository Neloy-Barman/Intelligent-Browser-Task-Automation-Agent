# Shared experiment utilities reused across evals/experiments runners.

import json
import os
import re
from pathlib import Path

COMPLETE_DATA_LABEL = "Complete Data"

# Options offered when a requested split already has results.
OVERWRITE_OPTION = "O"
STOP_OPTION = "S"


def slugify_name(value: str) -> str:
    """Convert a name into an underscore-separated file/folder-safe slug."""
    slug = re.sub(r"[^A-Za-z0-9]+", "_", value).strip("_")
    return slug or "unnamed"


def is_aggregate_runs_file(path) -> bool:
    """Return True when a runs JSON is the aggregate named after its dataset folder.

    Layout: evals/results/<dataset>/<experiment group>/<dataset>.json
    """
    path = Path(path)
    return path.stem == path.parent.name


def resolve_runs_files(runs_source) -> list:
    """Expand a folder, a file path or a list of those into runs JSON files.

    A folder contributes its direct *.json files except the aggregate
    <dataset>.json; a file is used as given. Order is preserved and duplicate
    paths are removed.
    """
    if isinstance(runs_source, (str, os.PathLike)):
        sources = [runs_source]
    else:
        sources = list(runs_source)

    files = []
    for source in sources:
        path = Path(source)
        if path.is_dir():
            candidates = sorted(path.glob("*.json"))
            if not candidates:
                raise ValueError(f"No JSON files found in {path}.")
            chunks = [item for item in candidates if not is_aggregate_runs_file(item)]
            if not chunks:
                raise ValueError(
                    f"No chunk JSON files found in {path} (only the aggregate was present)."
                )
            files.extend(chunks)
        elif path.is_file():
            files.append(path)
        else:
            raise FileNotFoundError(f"Runs path not found: {path}")

    unique = []
    seen = set()
    for item in files:
        resolved = item.resolve()
        if resolved not in seen:
            seen.add(resolved)
            unique.append(item)
    return unique


def extract_tool_calls(result):
    """Extract tool calls (with sequence numbers) from a crew run result."""
    tool_calls_list = []
    try:
        tasks_output = getattr(result, "tasks_output", None) or []
        if not tasks_output:
            return tool_calls_list
        messages = getattr(tasks_output[0], "messages", None) or []
        results_map = {
            m.get("tool_call_id"): m for m in messages if "tool_call_id" in m
        }
        seq = 0
        for msg in messages:
            if "tool_calls" in msg and msg["tool_calls"]:
                seq += 1
                for tc in msg["tool_calls"]:
                    res_msg = results_map.get(tc.get("id"), {}) or {}
                    tool_calls_list.append(
                        {
                            "sequence": seq,
                            "tool_name": tc.get("function", {}).get("name"),
                            "arguments": tc.get("function", {}).get("arguments"),
                            "content": res_msg.get("content", ""),
                        }
                    )
    except Exception as e:
        print(f"Error extracting tool calls: {e}")
    return tool_calls_list


def prepare_splits(split_numbers) -> list:
    """Convert split numbers (e.g. [1, 2, 3]) into split names
    (e.g. ['split1', 'split2', 'split3'])."""
    return [f"split{number}" for number in split_numbers]


def build_split_label(splits) -> str:
    """Build the split label used in experiment names and file names."""
    return ", ".join(splits) if splits else COMPLETE_DATA_LABEL


def build_experiment_name(dataset_name: str, splits, suffix: str = "") -> str:
    """Build the experiment name from the dataset name, selected splits and suffix."""
    return f"{dataset_name} ({build_split_label(splits)}){suffix}"


def build_experiment_group_name(dataset_name: str, suffix: str = "") -> str:
    """Build the experiment variant name shared by all of its chunks."""
    return f"{dataset_name}{suffix}"


def format_time_taken(seconds: float) -> str:
    """Format a duration in seconds as 'X minutes Y seconds'."""
    minutes = int(seconds // 60)
    secs = int(round(seconds % 60))
    return f"{minutes} minutes {secs} seconds"


def build_results_root(results_dir="evals/results") -> str:
    """Return the absolute results directory of the project."""
    return os.path.join(
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")),
        results_dir,
    )


def build_experiment_group_dir(
    dataset_name: str,
    experiment_group: str,
    results_dir="evals/results",
) -> str:
    """Return the folder that holds every chunk of an experiment variant."""
    return os.path.join(
        build_results_root(results_dir),
        slugify_name(dataset_name),
        slugify_name(experiment_group),
    )


def build_runs_file_path(
    dataset_name: str,
    experiment_group: str,
    split_label: str,
    results_dir="evals/results",
) -> str:
    """Build the path for a chunk runs file.

    Layout: <results_dir>/<dataset>/<experiment group>/<split label>.json
    Every part is slugified so names use only letters, digits and underscores.
    """
    return os.path.join(
        build_experiment_group_dir(dataset_name, experiment_group, results_dir),
        f"{slugify_name(split_label)}.json",
    )


def build_aggregate_runs_file_path(
    dataset_name: str,
    experiment_group: str,
    results_dir="evals/results",
) -> str:
    """Build the path of the aggregate runs file inside an experiment group folder."""
    return os.path.join(
        build_experiment_group_dir(dataset_name, experiment_group, results_dir),
        f"{slugify_name(dataset_name)}.json",
    )


def find_split_conflicts(
    dataset_name: str,
    experiment_group: str,
    requested_splits,
    results_dir="evals/results",
) -> list:
    """Find chunk runs files in the experiment folder that already used a split.

    Args:
        dataset_name: Dataset the experiment belongs to.
        experiment_group: Experiment variant name shared by its chunks.
        requested_splits: Split names the upcoming run will use.
        results_dir: Results directory relative to the project root.

    Returns:
        One dict per conflicting file with its path, file name, every split it
        already used and the splits that overlap the requested ones.
    """
    folder = build_experiment_group_dir(dataset_name, experiment_group, results_dir)
    aggregate_file = os.path.abspath(
        build_aggregate_runs_file_path(dataset_name, experiment_group, results_dir)
    )
    requested = set(requested_splits)
    conflicts = []

    if not os.path.isdir(folder):
        return conflicts

    for file_name in sorted(os.listdir(folder)):
        path = os.path.normpath(os.path.join(folder, file_name))
        if not file_name.endswith(".json") or os.path.abspath(path) == aggregate_file:
            continue
        used_splits = set()
        for entry in load_runs(path):
            used_splits.update(entry.get("splits") or [])
        overlap = sorted(used_splits & requested)
        if overlap:
            conflicts.append(
                {
                    "path": path,
                    "file_name": file_name,
                    "used_splits": sorted(used_splits),
                    "overlapping_splits": overlap,
                }
            )

    return conflicts


def confirm_split_overwrite(conflicts):
    """
    Report runs that already used a requested split and ask what to do.

    Args:
        conflicts: Conflict dicts returned by `find_split_conflicts()`.

    Returns:
        True when the user chooses to overwrite, False when they choose to stop.
    """
    print("=" * 60)
    print("SPLIT CONFLICT DETECTED")
    print("=" * 60)
    print("These runs already used a split from the current selection:")
    for conflict in conflicts:
        print(f"  {conflict['path']}")
        print(f"    existing splits : {', '.join(conflict['used_splits'])}")
        print(f"    overlapping     : {', '.join(conflict['overlapping_splits'])}")

    print()
    print(
        f"  {OVERWRITE_OPTION} - Overwrite: delete the conflicting JSON files "
        "and continue"
    )
    print(f"  {STOP_OPTION} - Stop: cancel the run and change the split values")

    while True:
        try:
            answer = input(f"Choose {OVERWRITE_OPTION} or {STOP_OPTION}: ")
        except EOFError:
            return False

        choice = answer.strip().upper()
        if choice == OVERWRITE_OPTION:
            return True
        if choice == STOP_OPTION:
            return False

        print(f"Invalid choice. Type {OVERWRITE_OPTION} or {STOP_OPTION}.")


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
    """Save experiment runs to a JSON file, creating its folders when missing."""
    os.makedirs(os.path.dirname(os.path.abspath(runs_file)), exist_ok=True)
    with open(runs_file, "w", encoding="utf-8") as f:
        json.dump(runs, f, indent=2, default=str)
