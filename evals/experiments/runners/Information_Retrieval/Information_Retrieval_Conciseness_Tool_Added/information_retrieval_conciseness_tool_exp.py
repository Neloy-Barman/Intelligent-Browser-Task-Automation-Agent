# Run command: python evals/experiments/runners/Information_Retrieval/Information_Retrieval_Conciseness_Tool_Added/information_retrieval_conciseness_tool_exp.py

import os
import sys

sys.path.insert(
    0,
    os.path.abspath(
        os.path.join(
            os.path.dirname(__file__),
            "..",
            "..",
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
from evals.experiments.experiment_flow import run_experiment
from evals.experiments.utils import extract_tool_calls

# Single crew instance reused for all examples
_browser_crew = BrowserAutomationCrew()

# Name of the conciseness tool, taken from the tool object itself so the check
# always matches the name the agent actually receives.
CONCISENESS_TOOL_NAME = make_content_concise.name

# Suffix marking the experiment that includes the conciseness tool step.
EXPERIMENT_SUFFIX = " - Conciseness Tool Added"


def summarize_conciseness_tool_calls(tool_calls):
    """
    Summarize where the conciseness tool appears in a tool-call sequence.

    Args:
        tool_calls: Tool-call entries produced by `extract_tool_calls()`.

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


def task(example):
    """Run the browser automation crew for a single dataset example."""
    result = _browser_crew.run(example.input[DATASET_B_INPUT_KEY])
    tool_calls = extract_tool_calls(result)
    return {
        "agent_output": str(result),
        "tool_calls_sequence": tool_calls,
        "token_usage": getattr(result, "token_usage", None),
        "conciseness_tool": summarize_conciseness_tool_calls(tool_calls),
    }


def main():
    run_experiment(
        dataset_name=DATASET_B_NAME,
        dataset_description=DATASET_B_DESCRIPTION,
        experiment_suffix=EXPERIMENT_SUFFIX,
        split_numbers=[
            # 1,
            # 2,
            # 3,
            # 4,
            5,
            6,
            7,
            8,
            9,
            10,
        ],
        task=task,
        crew=_browser_crew,
    )


if __name__ == "__main__":
    main()
