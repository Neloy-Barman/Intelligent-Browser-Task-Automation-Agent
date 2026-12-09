# Run command: python evals/experiments/recover_experiment.py

import os
import sys

sys.path.insert(
    0,
    os.path.abspath(
        os.path.join(
            os.path.dirname(__file__),
            "..",
            "..",
        ),
    ),
)

from phoenix.client import Client

from config.eval_config import DATASET_B_NAME, PHOENIX_BASE_URL
from evals.experiments.progress import (
    build_progress_file_path,
    build_progress_record,
    describe_experiment,
    list_dataset_experiments,
    save_progress_record,
)
from evals.experiments.utils import (
    build_experiment_group_name,
    build_split_label,
)

# Runner file per experiment suffix, printed after a record is written.
RUNNER_FILES = {
    "": "Information_Retrieval/information_retrieval_exp.py",
    " - Conciseness Tool Added": (
        "Information_Retrieval_Conciseness_Tool_Added/"
        "information_retrieval_conciseness_tool_exp.py"
    ),
    " - Conciseness Agent Added": (
        "Information_Retrieval_Conciseness_Agent_Added/"
        "information_retrieval_conciseness_agent_exp.py"
    ),
}


def parse_experiment_name(dataset_name, experiment_name):
    """Split '<dataset> (<splits>)<suffix>' into its splits and suffix."""
    prefix = f"{dataset_name} ("
    if not experiment_name.startswith(prefix) or ")" not in experiment_name:
        return None

    remainder = experiment_name[len(prefix) :]
    split_text, suffix = remainder.split(")", 1)
    splits = [part.strip() for part in split_text.split(",") if part.strip()]
    if not splits:
        return None
    return splits, suffix


def choose_experiment(experiments):
    """Print the dataset experiments and return the one the user picks."""
    print("Experiments of dataset", repr(DATASET_B_NAME), "(newest first):")
    for index, experiment in enumerate(experiments, start=1):
        print(
            f"  {index:>3}. {experiment.get('name')}"
            f"\n       id      : {experiment.get('id')}"
            f"\n       created : {experiment.get('created_at')}"
            f"\n       progress: {describe_experiment(experiment)}"
            f"\n       runs    : {experiment.get('successful_run_count')}/"
            f"{experiment.get('example_count')} completed, "
            f"{experiment.get('failed_run_count')} failed"
        )

    while True:
        try:
            answer = input("\nChoose an experiment number (blank to cancel): ").strip()
        except EOFError:
            return None

        if not answer:
            return None
        if not answer.isdigit():
            print("Invalid number.")
            continue

        position = int(answer) - 1
        if 0 <= position < len(experiments):
            return experiments[position]
        print(f"Choose a number between 1 and {len(experiments)}.")


def main():
    client = Client(base_url=PHOENIX_BASE_URL)
    dataset = client.datasets.get_dataset(dataset=DATASET_B_NAME)
    experiments = list_dataset_experiments(client, dataset.id)

    if not experiments:
        print(f"No experiments found for dataset {DATASET_B_NAME!r}.")
        return

    chosen = choose_experiment(experiments)
    if chosen is None:
        print("Cancelled.")
        return

    parsed = parse_experiment_name(DATASET_B_NAME, chosen.get("name", ""))
    if parsed is None:
        print(
            "This experiment name does not follow "
            "'<dataset> (<splits>)<suffix>' and cannot be recovered."
        )
        return
    splits, suffix = parsed

    experiment_group = build_experiment_group_name(DATASET_B_NAME, suffix)
    split_label = build_split_label(splits)
    progress_file = build_progress_file_path(
        DATASET_B_NAME,
        experiment_group,
        split_label,
    )

    record = build_progress_record(
        experiment_name=chosen.get("name"),
        dataset_name=DATASET_B_NAME,
        splits=splits,
        total_samples=chosen.get("example_count") or 0,
        experiment_id=chosen.get("id"),
        started_at=chosen.get("created_at"),
    )
    save_progress_record(progress_file, record)

    print()
    print("=" * 60)
    print("RECOVERY RECORD WRITTEN")
    print("=" * 60)
    print(f"  file       : {progress_file}")
    print(f"  experiment : {chosen.get('id')}")
    print(f"  progress   : {describe_experiment(chosen)}")
    print(f"  splits     : {', '.join(splits)}")

    runner_file = RUNNER_FILES.get(suffix)
    if runner_file:
        print()
        print("Now run the matching experiment runner and choose R to resume:")
        print(f"  python evals/experiments/runners/{runner_file}")
    else:
        print()
        print("Unknown experiment suffix; run the matching experiment runner and ")
        print("choose R to resume.")


if __name__ == "__main__":
    main()
