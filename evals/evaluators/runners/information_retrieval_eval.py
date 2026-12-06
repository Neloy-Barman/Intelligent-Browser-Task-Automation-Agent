# Run command: python evals/evaluators/runners/information_retrieval_eval.py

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
        ),
    ),
)

from config.base_config import BASE_DIR
from evals.evaluators.evaluator import evaluate_experiment

if __name__ == "__main__":
    RUNS_FILE = str(
        BASE_DIR / "evals" / "results" / "Information_Retrieval_runs.json",
    )

    # Correctness evaluation
    summaries = evaluate_experiment(
        runs_file=RUNS_FILE,
        # count=5,
        count=1,
        evaluator_name="correctness",
    )

    # # Conciseness evaluation
    # summaries = evaluate_experiment(
    #     runs_file=RUNS_FILE,
    #     count=5,
    #     evaluator_name="conciseness",
    # )

    for summary in summaries:
        error_count = sum(1 for result in summary["results"] if result.get("error"))
        print(
            f"{summary['experiment_name']} ({summary['evaluator_name']}): "
            f"{summary['label_counts']} "
            f"(total {summary['total_samples']}, errors {error_count})"
        )
        for result in summary["results"]:
            if result.get("error"):
                print(
                    f"  error: {result['dataset_example_id']} -> " f"{result['error']}"
                )
