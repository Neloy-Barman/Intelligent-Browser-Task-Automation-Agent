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
from custom_tools.make_content_concise import make_content_concise
from evals.experiments.runner import ExperimentRunner
from evals.experiments.utils import (
    build_experiment_group_name,
    build_experiment_name,
    build_runs_file_path,
    build_split_label,
    find_split_conflicts,
    format_time_taken,
    load_runs,
    prepare_splits,
    save_runs,
)

# Single crew instance reused for all examples
_browser_crew = BrowserAutomationCrew()

# Run tracking
_failed_count = 0

# Name of the conciseness tool, taken from the tool object itself so the check
# always matches the name the agent actually receives.
CONCISENESS_TOOL_NAME = make_content_concise.name

# Suffix marking experiments that include the conciseness step.
EXPERIMENT_SUFFIX = " - Conciseness Added"

# Options offered when a requested split already has results.
OVERWRITE_OPTION = "O"
STOP_OPTION = "S"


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


def summarize_conciseness_tool_calls(tool_calls):
    """
    Summarize where the conciseness tool appears in a tool-call sequence.

    Args:
        tool_calls: Tool-call entries produced by `_extract_tool_calls()`.

    Returns:
        A dict with `called` (whether the tool ran at all), `call_count` (how
        many times it ran) and `is_last` (whether the final tool call is the
        conciseness tool).
    """
    matching_calls = [
        call for call in tool_calls if call.get("tool_name") == CONCISENESS_TOOL_NAME
    ]
    return {
        "called": bool(matching_calls),
        "call_count": len(matching_calls),
        "is_last": bool(matching_calls)
        and tool_calls[-1].get("tool_name") == CONCISENESS_TOOL_NAME,
    }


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


# Previous task implementation, kept for reference and easy revert.
# It returned only the agent output, the tool-call sequence and the token usage.
# To revert, comment out the new `task()` below and uncomment this one.
#
# def task(example):
#     """Run the browser automation crew for a single dataset example."""
#     global _failed_count
#     question = example.input[DATASET_B_INPUT_KEY]
#     try:
#         result = _browser_crew.run(question)
#         token_usage = getattr(result, "token_usage", None)
#         return {
#             "agent_output": str(result),
#             "tool_calls_sequence": _extract_tool_calls(result),
#             "token_usage": token_usage,
#         }
#     except Exception as e:
#         _failed_count += 1
#         print(f"Sample failed: {e}")
#         return {
#             "agent_output": f"FAILED: {e}",
#             "tool_calls_sequence": [],
#             "token_usage": None,
#         }


def task(example):
    """Run the browser automation crew for a single dataset example."""
    global _failed_count
    question = example.input[DATASET_B_INPUT_KEY]
    try:
        result = _browser_crew.run(question)
        token_usage = getattr(result, "token_usage", None)
        tool_calls = _extract_tool_calls(result)
        return {
            "agent_output": str(result),
            "tool_calls_sequence": tool_calls,
            "token_usage": token_usage,
            "conciseness_tool": summarize_conciseness_tool_calls(tool_calls),
        }
    except Exception as e:
        _failed_count += 1
        print(f"Sample failed: {e}")
        return {
            "agent_output": f"FAILED: {e}",
            "tool_calls_sequence": [],
            "token_usage": None,
            "conciseness_tool": summarize_conciseness_tool_calls([]),
        }


def main():
    splits = [
        1,
        2,
        # 3,
        # 4,
        # 5,
        # 6,
        # 7,
        # 8,
        # 9,
        # 10,
    ]
    splits = prepare_splits(splits)
    split_label = build_split_label(splits)
    experiment_group = build_experiment_group_name(DATASET_B_NAME, EXPERIMENT_SUFFIX)
    experiment_name = build_experiment_name(DATASET_B_NAME, splits, EXPERIMENT_SUFFIX)
    # Each chunk gets its own runs file inside
    # evals/results/<dataset>/<experiment group>/, so different split sets are
    # never mixed into the same JSON.
    runs_file = build_runs_file_path(DATASET_B_NAME, experiment_group, split_label)

    # Refuse to run splits that were already used in this experiment variant
    # unless the user explicitly confirms deleting the previous results.
    conflicts = find_split_conflicts(DATASET_B_NAME, experiment_group, splits)
    if conflicts:
        if not confirm_split_overwrite(conflicts):
            print("Stopped. Change the split values and run again.")
            try:
                _browser_crew.close()
            except Exception as error:
                print(f"Cleanup warning: {error}")
            sys.exit(1)
        for conflict in conflicts:
            os.remove(conflict["path"])
            print(f"Deleted {conflict['path']}")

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

    runs = load_runs(runs_file)
    runs.append(entry)
    save_runs(runs_file, runs)
    print(f"Saved run metadata to {runs_file}")


if __name__ == "__main__":
    main()
