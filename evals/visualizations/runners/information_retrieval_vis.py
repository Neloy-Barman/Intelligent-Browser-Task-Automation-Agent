# Run command: python evals/visualizations/runners/information_retrieval_vis.py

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
from evals.visualizations import visualize_runs


if __name__ == "__main__":
    RUNS_FILE = str(
        BASE_DIR / "evals" / "results" / "Information_Retrieval_runs.json"
    )

    output_path = visualize_runs(RUNS_FILE)
    print(f"[visualize_runs] saved chart to {output_path}")
