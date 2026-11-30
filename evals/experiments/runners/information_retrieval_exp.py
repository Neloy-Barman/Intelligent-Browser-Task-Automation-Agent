# Run command: python evals/experiments/runners/information_retrieval_exp.py

import os
import sys
import time

sys.path.insert(
    0,
    os.path.abspath(
        os.path.join(
            os.path.dirname(__file__),
            "..",
            "..",
            "..",
        ),
    ),
)

from browser_automation_crew import BrowserAutomationCrew
from config.eval_config import (
    DATASET_B_DESCRIPTION,
    DATASET_B_INPUT_KEY,
    DATASET_B_NAME,
)
from evals.experiments.runner import ExperimentRunner
from evals.experiments.utils import (
    build_experiment_name,
    build_runs_file_path,
    format_time_taken,
    load_runs,
    prepare_splits,
    save_runs,
)

# Single crew instance reused for all examples
_browser_crew = BrowserAutomationCrew()

EXPERIMENT_RUNS_FILE = build_runs_file_path(DATASET_B_NAME)

# Run tracking
_failed_count = 0


def _extract_tool_calls(result):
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


def task(example):
    """Run the browser automation crew for a single dataset example."""
    global _failed_count
    question = example.input[DATASET_B_INPUT_KEY]
    try:
        result = _browser_crew.run(question)
        token_usage = getattr(result, "token_usage", None)
        return {
            "agent_output": str(result),
            "tool_calls_sequence": _extract_tool_calls(result),
            "token_usage": token_usage,
        }
    except Exception as e:
        _failed_count += 1
        print(f"Sample failed: {e}")
        return {
            "agent_output": f"FAILED: {e}",
            "tool_calls_sequence": [],
            "token_usage": None,
        }


def main():
    splits = [
        # 1,
        # 2,
        # 3,
        # 4,
        # 5,
        # 6,
        # 7,
        # 8,
        9,
        10,
    ]
    splits = prepare_splits(splits)
    experiment_name = build_experiment_name(DATASET_B_NAME, splits)

    print("=" * 60)
    print("EXPERIMENT STARTED")
    print(f"   Name: {experiment_name}")
    print("=" * 60)

    runner = ExperimentRunner()

    # Reset failed counter
    global _failed_count
    _failed_count = 0

    # Determine total samples up front (respecting splits).
    dataset = runner.client.datasets.get_dataset(
        dataset=DATASET_B_NAME,
        splits=splits if splits else None,
    )
    total_samples = len(
        dataset.examples,
    )

    start_time = time.time()

    exp = runner.run(
        dataset_name=DATASET_B_NAME,
        task=task,
        experiment_name=experiment_name,
        evaluators=None,
        splits=splits if splits else None,
        experiment_description=DATASET_B_DESCRIPTION,
    )

    elapsed = time.time() - start_time

    print("=" * 60)
    print("EXPERIMENT FINISHED")
    print("=" * 60)
    print(f"Experiment: {exp}")
    print("  Experiment ID:", exp.get("experiment_id"))
    print("  Dataset ID:", exp.get("dataset_id"))

    entry = {
        "experiment_name": experiment_name,
        "total_samples": total_samples,
        "failed_samples": _failed_count,
        "splits": list(splits) if splits else [],
        "time_taken": format_time_taken(elapsed),
        "experiment_id": exp.get("experiment_id"),
        "dataset_id": exp.get("dataset_id"),
        "experiment_description": DATASET_B_DESCRIPTION,
        "dataset_name": DATASET_B_NAME,
    }

    runs = load_runs(EXPERIMENT_RUNS_FILE)
    runs.append(entry)
    save_runs(EXPERIMENT_RUNS_FILE, runs)
    print(f"Saved run metadata to {EXPERIMENT_RUNS_FILE}")


if __name__ == "__main__":
    main()
