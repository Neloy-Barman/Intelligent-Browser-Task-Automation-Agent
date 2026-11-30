# LLM-as-Judge Evaluation

This folder runs LLM-as-Judge evaluations over completed Phoenix experiments.

## Files

| File                                                     | Purpose                                                                                                                                                         |
| -------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `evaluators/__init__.py`                                 | Evaluator definitions. Imports the prompt variables from `templates/`, builds the `correctness` and `conciseness` evaluators with the shared `decision_llm`, and exposes the `EVALUATORS` registry. |
| `evaluators/utils.py`                                    | Shared evaluator helpers: `is_missing_output()`.                                                                                                               |
| `evaluators/templates/`                                  | Prompt template modules, e.g. `correctness.py` exposing `CORRECTNESS_PROMPT`.                                                                                   |
| `evaluators/evaluator.py`                                | Reusable evaluation orchestrator: `get_evaluator_config()`, `judge_row()`, `evaluate_experiment()` and `evaluate_experiments()`. Reuses existing Phoenix evaluations, judges missing runs, logs new scores, and updates the JSON after every experiment. |
| `evaluators/runners/`                                    | Per-task evaluation runner scripts.                                                                                                                            |
| `evaluators/runners/information_retrieval_eval.py`       | Runner that evaluates the Information Retrieval experiments.                                                                                                    |
| `visualizations/loader.py`                               | Loads a runs JSON, sums `total_samples` across all chunks, and aggregates every evaluator's label counts plus `errors`.                                          |
| `visualizations/chart.py`                                | Renders the dark dashboard bar chart from the aggregated data and saves it as a PNG.                                                                            |
| `visualizations/visualizer.py`                           | Orchestrator: `visualize_runs(runs_file)` loads the JSON, derives names/counts, and writes the chart to `results/visualizations/`.                             |
| `visualizations/runners/information_retrieval_vis.py`    | Runner that passes only the Information Retrieval runs JSON path.                                                                                               |
| `experiments/loader.py`                                  | Data loading helpers and Phoenix querying. Reads the runs JSON, fetches experiments/runs/examples from Phoenix, queries existing evaluations, builds judge input rows, and persists results back to the JSON file. |

## What it evaluates

The current setup supports two evaluators:

| Evaluator | Input fields | Description |
|---|---|---|
| `correctness` | `query` (dataset `input.question`), `expected_answer` (dataset `output.expected_answer`), `agent_output` (run `agent_output`) | Custom judge. Labels the run `correct` or `incorrect`. |
| `conciseness` | `input` (dataset `input.question`), `output` (run `agent_output`) | Phoenix built-in `ConcisenessEvaluator`. Judges how concise the agent output is. |

## Prerequisites

1. **Phoenix** is running at `http://localhost:6006` (configured in `config/eval_config.py`).
2. **LM Studio** is running at `http://localhost:1234/v1` with the model loaded (configured in `config/llm_config.py`).
3. The experiment runs metadata file exists, e.g. `evals/results/Information_Retrieval_runs.json`.

## Run the default evaluation

The default `__main__` block of the `information_retrieval_eval.py` runner evaluates the first 5 experiments with the `correctness` judge (the `conciseness` block is commented out below it):

```bash
python evals/evaluators/runners/information_retrieval_eval.py
```

You can also run it as a module:

```bash
python -m evals.evaluators.runners.information_retrieval_eval
```

The active call is equivalent to:

```python
from config.base_config import BASE_DIR
from evals.evaluators.evaluator import evaluate_experiment

evaluate_experiment(
    runs_file=str(BASE_DIR / "evals" / "results" / "Information_Retrieval_runs.json"),
    count=5,
    evaluator_name="correctness",
)
```

## Call from another Python file

Import the runner and call it with your own parameters:

```python
from config.base_config import BASE_DIR
from evals.evaluators.evaluator import evaluate_experiment

summaries = evaluate_experiment(
    runs_file=str(BASE_DIR / "evals" / "results" / "Information_Retrieval_runs.json"),
    count=2,                 # evaluate the first 2 experiments in the JSON
    evaluator_name="correctness",
)
```

To run several evaluators in sequence:

```python
from evals.evaluators.evaluator import evaluate_experiments

summaries = evaluate_experiments(
    runs_file="...",
    count=4,
    evaluator_names=["correctness", "conciseness"],
)
```

## Parameters

| Parameter        | Type  | Description                                                                                                |
| ---------------- | ----- | ---------------------------------------------------------------------------------------------------------- |
| `runs_file`      | `str` | Path to the experiment runs JSON, e.g. `evals/results/Information_Retrieval_runs.json`.                    |
| `count`          | `int` | Number of experiments to evaluate from the start of the JSON file. Must be between `1` and `len(entries)`. |
| `evaluator_name` | `str` | Name of a registered evaluator in `evals/evaluators/` (`EVALUATORS`). Currently `"correctness"` or `"conciseness"`.  |

## Resume behavior

Before calling the LLM, the runner queries Phoenix for existing evaluations with the same evaluator name. A run is reused if Phoenix already has a non-error label for it. This lets you resume a batch after an interruption without re-judging already processed rows.

## Console output

Each step prints a short prefixed message so you can follow the flow:

- `[load_experiment_entries]` — file read, count validation, selected experiment names.
- `[fetch_experiment_runs]` — runs fetched from Phoenix.
- `[fetch_dataset_examples]` — examples fetched, optionally filtered to the runs being evaluated.
- `[prepare_evaluation_rows]` — rows joined by `dataset_example_id`.
- `[fetch_existing_evaluations]` — count of existing Phoenix evaluations found.
- `[judge_row]` — label, score, and explanation for a freshly judged run.
- `[evaluate_experiment] reused ...` — when an existing evaluation is reused.
- `[evaluate_experiment] skipped ...` — when a run has a `None` agent output and is counted as an error.
- `[evaluate_experiment] error: ...` — summary of rows that failed judging.
- `[update_runs_file]` — JSON file updated after each experiment.

## JSON output

After each experiment finishes, the runs JSON is updated with an `evaluation` list. Every label known to the evaluator is included, even if its count is `0`. Rows that fail judging are recorded in an `errors` list instead of a label count. The experiment-level total is already stored in `total_samples`, so it is not duplicated here:

```json
{
  "experiment_name": "Information Retrieval (split1)",
  "total_samples": 10,
  ...,
  "evaluation": [
    {
      "correctness": {
        "incorrect": 2,
        "correct": 8,
        "errors": []
      }
    },
    {
      "conciseness": {
        "verbose": 9,
        "concise": 0,
        "errors": [
          {"example_id": "ex10", "error": "unexpected evaluator error"}
        ]
      }
    }
  ]
}
```

If the same evaluator is run again, the existing entry is replaced rather than duplicated.

## Visualize evaluation results

The visualization reads the same runs JSON and needs nothing else:

```bash
python evals/visualizations/runners/information_retrieval_vis.py
```

Only the JSON path is passed:

```python
from evals.visualizations import visualize_runs

visualize_runs("evals/results/Information_Retrieval_runs.json")
```

What it does dynamically:

- Sums `total_samples` across every chunk in the JSON (a single object or a list).
- Aggregates each evaluator's label counts and `errors` arrays across all chunks.
- Uses `dataset_name` as the chart title, one hue per evaluator, labels sorted alphabetically (first = solid hue, next = darker), and a light bar for errors.
- Writes the PNG to `evals/results/visualizations/<experiment>_bar_chart.png`.

## Add a new evaluator

1. Put the prompt in `evals/evaluators/templates/<name>.py` as a module-level variable, e.g. `CORRECTNESS_PROMPT`, and import it in `evals/evaluators/__init__.py`.
2. Define the evaluator in `evals/evaluators/__init__.py` (a custom `ClassificationEvaluator` or a Phoenix built-in evaluator) using the shared `decision_llm`.
3. Add it to `EVALUATORS` with its input-field schema:

```python
EVALUATORS["my_evaluator"] = {
    "evaluator": my_evaluator,
    "input_fields": {
        "input": ("example", "input.question"),
        "output": ("run", "agent_output"),
    },
}
```

4. Run it:

```python
from evals.evaluators.evaluator import evaluate_experiment

evaluate_experiment(
    runs_file="...",
    count=1,
    evaluator_name="conciseness",
)
```
