# Run command: python evals/experiments/runners/Information_Retrieval/Information_Retrieval_Conciseness_Agent_Added/information_retrieval_conciseness_agent_exp.py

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
from evals.experiments.experiment_flow import run_experiment
from evals.experiments.utils import extract_tool_calls

# Single crew instance reused for all examples
_browser_crew = BrowserAutomationCrew()

# Suffix marking the experiment that runs the conciseness agent in the crew.
EXPERIMENT_SUFFIX = " - Conciseness Agent Added"


def task(example):
    """Run the browser automation crew for a single dataset example."""
    result = _browser_crew.run(example.input[DATASET_B_INPUT_KEY])
    return {
        "agent_output": str(result),
        "tool_calls_sequence": extract_tool_calls(result),
        "token_usage": getattr(result, "token_usage", None),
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
