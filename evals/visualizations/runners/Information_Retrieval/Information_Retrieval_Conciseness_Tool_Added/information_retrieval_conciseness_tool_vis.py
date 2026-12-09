# Run command: python evals/visualizations/runners/Information_Retrieval/Information_Retrieval_Conciseness_Tool_Added/information_retrieval_conciseness_tool_vis.py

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
    BASE_DIR
    / "evals"
    / "results"
    / "Information_Retrieval"
    / "Information_Retrieval_Conciseness_Tool_Added"
)

# To visualize specific chunk files instead of the whole experiment folder, pass
# a list of paths:
# RUNS_SOURCE = [
#     BASE_DIR
#     / "evals"
#     / "results"
#     / "Information_Retrieval"
#     / "Information_Retrieval_Conciseness_Tool_Added"
#     / "split1_split2.json",
# ]

# Custom chart names. Supports:
#   "header": {"title": ..., "subtitle": ...}           -> top-left header
#   "evaluator_names": {evaluator_name: display_name}  -> group headings + legend
#   "tile_labels": {evaluator_name: stored_label}      -> top tile percentage
#   {evaluator_name: {stored_label: display_label}}    -> level names
#   {stored_label: display_label}                      -> level names for all
# Title and subtitle accept {experiment} and {total}. Leave as None to keep the
# current pretty labels.
LABEL_NAMES = {
    "header": {
        "title": "Conciseness Tool Addition Evaluation",
        "subtitle": "Information Retrieval - {total} samples",
    },
    "evaluator_names": {
        "conciseness_tool_called": "Tool Called",
        "conciseness_tool_call_count": "Call Count",
        "conciseness_tool_is_last": "Is Last? ",
    },
    "tile_labels": {
        "conciseness_tool_called": "called",
        "conciseness_tool_call_count": "called_once",
        "conciseness_tool_is_last": "is_last",
    },
    "conciseness_tool_called": {
        "called": "Called",
        "not_called": "Not called",
    },
    "conciseness_tool_call_count": {
        "not_called": "Zero",
        "called_once": "One",
        "called_multiple": "Multiple",
    },
    "conciseness_tool_is_last": {
        "is_last": "Last",
        "not_last": "Not last",
        "not_called": "Never",
    },
}

if __name__ == "__main__":
    output_paths = visualize_runs(
        runs_source=RUNS_SOURCE,
        label_names=LABEL_NAMES,
    )

    for output_path in output_paths:
        print(f"[visualize_runs] saved chart to {output_path}")
