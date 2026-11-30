# Run command: python evals/experiments/runners/demo.py

import os
import sys

sys.path.insert(
    0,
    os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")),
)

from phoenix.client import Client

from config.eval_config import DATASET_A_INPUT_KEY, DATASET_A_NAME, PHOENIX_BASE_URL

# Ensure crew/agents are importable
from crew import crew


def task(example):
    """Run the browser automation crew for a single dataset example."""
    task_text = example.input[DATASET_A_INPUT_KEY]
    result = crew.kickoff(inputs={"user_task": task_text})
    return str(result)


def evaluator(output, expected=None, **kwargs):
    """Basic evaluator: returns True if output is non-empty."""
    return bool(output and str(output).strip())


def main():
    client = Client(
        base_url=PHOENIX_BASE_URL,
    )
    dataset = client.datasets.get_dataset(
        name=DATASET_A_NAME,
    )
    experiment = client.experiments.run_experiment(
        dataset=dataset,
        task=task,
        evaluators=[evaluator],
        experiment_name=f"{DATASET_A_NAME}-run",
        print_summary=True,
    )
    print("Experiment finished:", experiment)


if __name__ == "__main__":
    main()
