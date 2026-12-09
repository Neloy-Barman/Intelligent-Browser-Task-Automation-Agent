# Run command: python evals/visualizations/runners/Information_Retrieval/Information_Retrieval/information_retrieval_vis.py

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
from evals.visualizations import visualize_runs

# Either the experiment folder (all its chunk JSONs are combined into one
# collective chart, the aggregate is skipped) or a list of direct runs JSON
# paths (also combined into one collective chart).
RUNS_SOURCE = str(
    BASE_DIR / "evals" / "results" / "Information_Retrieval" / "Information_Retrieval"
)

# To visualize specific chunk files instead of the whole experiment folder, pass
# a list of paths:
# RUNS_SOURCE = [
#     BASE_DIR
#     / "evals"
#     / "results"
#     / "Information_Retrieval"
#     / "Information_Retrieval"
#     / "split1.json",
# ]

LABEL_NAMES = {
    "header": {
        "title": "Correctness & Conciseness Evaluation",
        "subtitle": "Information Retrieval - {total} samples",
    }
}

if __name__ == "__main__":
    output_paths = visualize_runs(
        runs_source=RUNS_SOURCE,
        label_names=LABEL_NAMES,
    )

    for output_path in output_paths:
        print(f"[visualize_runs] saved chart to {output_path}")
