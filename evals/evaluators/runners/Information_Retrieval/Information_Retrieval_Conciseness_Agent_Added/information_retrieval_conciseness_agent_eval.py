# Run command: python evals/evaluators/runners/Information_Retrieval/Information_Retrieval_Conciseness_Agent_Added/information_retrieval_conciseness_agent_eval.py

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

from config.base_config import BASE_DIR
from evals.evaluators.evaluator import evaluate_runs

# Either the experiment folder (all its chunk JSONs are evaluated, the aggregate
# is skipped) or a list of direct runs JSON paths.
RUNS_PATH = str(
    BASE_DIR
    / "evals"
    / "results"
    / "Information_Retrieval"
    / "Information_Retrieval_Conciseness_Agent_Added"
    # / "split3_split4.json"
    / "split5_split6_split7_split8_split9_split10.json"
)

# To evaluate specific chunk files instead of the whole experiment folder, pass
# a list of paths:
# RUNS_PATH = [
#     BASE_DIR
#     / "evals"
#     / "results"
#     / "Information_Retrieval"
#     / "Information_Retrieval_Conciseness_Tool_Added"
#     / "split1_split2.json",
# ]

EVALUATOR_NAMES = [
    "correctness",
    "conciseness",
]

if __name__ == "__main__":
    summaries = evaluate_runs(
        runs_source=RUNS_PATH,
        evaluator_names=EVALUATOR_NAMES,
    )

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
