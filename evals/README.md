# LLM-as-Judge Evaluation

This folder runs LLM-as-Judge evaluations over completed Phoenix experiments.

## Files

| File                                                     | Purpose                                                                                                                                                         |
| -------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `evaluators/__init__.py`                                 | Evaluator definitions. Imports the prompt variables from `templates/`, builds the `correctness` and `conciseness` evaluators with the shared `decision_llm`, registers the code-based conciseness tool evaluators, and exposes the `EVALUATORS` registry. |
| `evaluators/conciseness_tool.py`                         | Code-based evaluators over the agent's nested `conciseness_tool` output: `conciseness_tool_called`, `conciseness_tool_call_count` and `conciseness_tool_is_last`, built with `create_evaluator(kind="code")`. |
| `evaluators/utils.py`                                    | Shared evaluator helpers: `is_missing_output()`.                                                                                                               |
| `evaluators/templates/`                                  | Prompt template modules, e.g. `correctness.py` exposing `CORRECTNESS_PROMPT`.                                                                                   |
| `evaluators/evaluator.py`                                | Reusable evaluation orchestrator: `get_evaluator_config()`, `judge_row()`, `evaluate_experiment()`, `evaluate_experiments()` and `evaluate_runs()`. Reuses existing Phoenix evaluations, judges missing runs, logs new scores, and updates the JSON after every experiment. |
| `evaluators/runners/`                                    | Per-task evaluation runner scripts.                                                                                                                            |
| `evaluators/runners/Information_Retrieval/Information_Retrieval/information_retrieval_eval.py` | Runner for the Information Retrieval experiment: evaluates the chunks of the `Information_Retrieval` experiment folder (`evals/results/Information_Retrieval/Information_Retrieval`, every chunk JSON, aggregate skipped) with the `correctness` judge, or a given list of JSON paths. |
| `evaluators/runners/Information_Retrieval/Information_Retrieval_Conciseness_Added/information_retrieval_conciseness_eval.py` | Runner for the conciseness experiment: evaluates the `conciseness_tool_*` code-based evaluators over the `Information_Retrieval_Conciseness_Added` experiment folder (`evals/results/Information_Retrieval/Information_Retrieval_Conciseness_Added`, every chunk JSON, aggregate skipped). |
| `visualizations/loader.py`                               | Loads a runs source (folder/file/list), sums `total_samples` across all chunks, and aggregates every evaluator's label counts plus `errors`.                                          |
| `visualizations/chart.py`                                | Renders the dark dashboard bar chart from the aggregated data and saves it as a PNG.                                                                            |
| `visualizations/visualizer.py`                           | Orchestrator: `visualize_runs(runs_source)` resolves a runs source, builds the chart data for each JSON, and writes `<runs file stem>_bar_chart.png` into that JSON's `visualizations/` folder; a folder source expands to its chunk JSONs (aggregate skipped).      |
| `visualizations/runners/Information_Retrieval/Information_Retrieval/information_retrieval_vis.py` | Runner for the Information Retrieval visualization: `visualize_runs()` over the whole `Information_Retrieval` experiment folder (all chunk JSONs, aggregate skipped) or a list of JSON paths. |
| `visualizations/runners/Information_Retrieval/Information_Retrieval_Conciseness_Added/information_retrieval_conciseness_vis.py` | Runner for the conciseness experiment visualization: `visualize_runs()` over the `Information_Retrieval_Conciseness_Added` experiment folder (all chunk JSONs, aggregate skipped) or a list of JSON paths. |
| `experiments/loader.py`                                  | Data loading helpers and Phoenix querying. Reads the runs JSON, fetches experiments/runs/examples from Phoenix, queries existing evaluations, builds judge input rows, and persists results back to the JSON file. |

## What it evaluates

The current setup supports five evaluators:

| Evaluator | Input fields | Description |
|---|---|---|
| `correctness` | `query` (dataset `input.question`), `expected_answer` (dataset `output.expected_answer`), `agent_output` (run `agent_output`) | Custom judge. Labels the run `correct` or `incorrect`. |
| `conciseness` | `input` (dataset `input.question`), `output` (run `agent_output`) | Phoenix built-in `ConcisenessEvaluator`. Judges how concise the agent output is. |
| `conciseness_tool_called` | `conciseness_tool` (run `conciseness_tool`) | Code-based. Labels the run `called` or `not_called`. |
| `conciseness_tool_call_count` | `conciseness_tool` (run `conciseness_tool`) | Code-based. Labels the run `not_called`, `called_once` or `called_multiple`; the exact count is stored as the score. |
| `conciseness_tool_is_last` | `conciseness_tool` (run `conciseness_tool`) | Code-based. Labels the run `is_last`, `not_last` or `not_called`. |

## Prerequisites

1. **Phoenix** is running at `http://localhost:6006` (configured in `config/eval_config.py`).
2. **LM Studio** is running at `http://localhost:1234/v1` with the model loaded (configured in `config/llm_config.py`).
3. The experiment runs metadata file exists, e.g. `evals/results/Information_Retrieval/Information_Retrieval/Information_Retrieval.json` (chunk files live under `evals/results/<dataset>/<experiment group>/<split label>.json`).

## Run the default evaluation

The default `__main__` block of the `information_retrieval_eval.py` runner evaluates the information retrieval experiment chunks with the `correctness` judge. It reads the whole experiment folder `evals/results/Information_Retrieval/Information_Retrieval` (every chunk JSON, skipping the aggregate) or a list of explicit JSON paths:

```bash
python evals/evaluators/runners/Information_Retrieval/Information_Retrieval/information_retrieval_eval.py
```

The active call is equivalent to:

```python
from config.base_config import BASE_DIR
from evals.evaluators.evaluator import evaluate_runs

summaries = evaluate_runs(
    runs_source=str(
        BASE_DIR
        / "evals"
        / "results"
        / "Information_Retrieval"
        / "Information_Retrieval"
    ),
    evaluator_names=["correctness"],
)
```

## Call from another Python file

Import the runner and call it with your own parameters:

```python
from config.base_config import BASE_DIR
from evals.evaluators.evaluator import evaluate_experiment

summaries = evaluate_experiment(
    runs_file=str(
        BASE_DIR
        / "evals"
        / "results"
        / "Information_Retrieval"
        / "Information_Retrieval"
        / "Information_Retrieval.json"
    ),
    count=2,                 # evaluate the first 2 experiments in the JSON
    evaluator_name="correctness",
)
```

The folder-based batch helper replaces this for the whole experiment:

```python
from evals.evaluators.evaluator import evaluate_runs

summaries = evaluate_runs(
    runs_source=str(
        BASE_DIR
        / "evals"
        / "results"
        / "Information_Retrieval"
        / "Information_Retrieval"
    ),
    evaluator_names=["correctness"],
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

The equivalent batch helper is:

```python
from evals.evaluators.evaluator import evaluate_runs

summaries = evaluate_runs(
    runs_source="evals/results/Information_Retrieval/Information_Retrieval",
    evaluator_names=["correctness", "conciseness"],
)
```

`evaluate_runs(runs_source, evaluator_names, count=None)` accepts:

- a folder -> every direct `*.json` file inside it, skipping the aggregate `<dataset>.json`;
- a single file -> that file only;
- a list of files/folders -> each evaluated in order.

`count` defaults to `None` (evaluate every experiment entry per file); pass an int to limit experiments per file.

To run the code-based conciseness tool evaluators:

```python
from evals.evaluators.evaluator import evaluate_experiments

summaries = evaluate_experiments(
    runs_file="evals/results/Information_Retrieval/Information_Retrieval_Conciseness_Added/split1_split2.json",
    count=1,
    evaluator_names=[
        "conciseness_tool_called",
        "conciseness_tool_call_count",
        "conciseness_tool_is_last",
    ],
)
```

These read the run output `conciseness_tool` (`called`, `call_count`, `is_last`), so they need a runs JSON produced by an experiment that includes the conciseness step. If a run output does not contain the field at all, the registry default `{}` is used and the run is labelled `not_called` — it is not treated as an error.

## Parameters

| Parameter        | Type  | Description                                                                                                |
| ---------------- | ----- | ---------------------------------------------------------------------------------------------------------- |
| `runs_file`      | `str` | Path to a single experiment runs JSON, e.g. `evals/results/<dataset>/<experiment group>/<split label>.json`. |
| `count`          | `int` | Number of experiments to evaluate from the start of the JSON file. Must be between `1` and `len(entries)`. `None` evaluates every entry. |
| `evaluator_name` | `str` | Name of a registered evaluator in `evals/evaluators/` (`EVALUATORS`): `"correctness"`, `"conciseness"`, `"conciseness_tool_called"`, `"conciseness_tool_call_count"` or `"conciseness_tool_is_last"`.  |
| `runs_source`    | `str` or `list[str]` | Source for `evaluate_runs()`: folder, file path, or list of those. Folders expand to their chunk JSONs (aggregate skipped). |
| `evaluator_names` | `list[str]` | Evaluator names for `evaluate_runs()` / `evaluate_experiments()`. |

## Resume behavior

Before calling the LLM, the runner queries Phoenix for existing evaluations with the same evaluator name. A run is reused if Phoenix already has a non-error label for it. This lets you resume a batch after an interruption without re-judging already processed rows.

## Console output

Each step prints a short prefixed message so you can follow the flow:

- `[load_experiment_entries]` — file read, count validation, selected experiment names.
- `[evaluate_runs] file: ...` — runs file selected from a folder source, folder expansion.
- `[evaluate_runs] files: ...` — files evaluated by the batch helper.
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

The visualization reads a runs source and needs nothing else:

```bash
python evals/visualizations/runners/Information_Retrieval/Information_Retrieval/information_retrieval_vis.py
```

A folder can be passed (all its chunk JSONs are visualized, aggregate skipped):

```python
from evals.visualizations import visualize_runs

output_paths = visualize_runs(
    "evals/results/Information_Retrieval/Information_Retrieval"
)
```

Or explicit JSON files:

```python
from evals.visualizations import visualize_runs

output_paths = visualize_runs(
    [
        "evals/results/Information_Retrieval/Information_Retrieval/split1.json",
        "evals/results/Information_Retrieval/Information_Retrieval/split4_split5_split6.json",
    ]
)
```

What it does dynamically:

- Resolves the runs source into chunk JSONs (a folder expands to its direct chunk JSONs, skipping the aggregate).
- Sums `total_samples` across every chunk in each JSON (a single object or a list).
- Aggregates each evaluator's label counts and `errors` arrays across all chunks.
- Uses `dataset_name` as the chart title, one hue per evaluator, labels sorted alphabetically (first = solid hue, next = darker), and a light bar for errors.
- Writes the PNG to `<runs file folder>/visualizations/<runs file stem>_bar_chart.png`, so every JSON file in a folder gets its own chart (e.g. `split1.json` → `split1_bar_chart.png`).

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

For a code-based evaluator, skip the prompt and LLM steps: define it with `phoenix.evals.create_evaluator(name=..., kind="code")` in a module beside `conciseness_tool.py`, attach its `labels` list, and register it with `"annotator_kind": "CODE"`. Add `"input_defaults"` when a missing run field should fall back to a value instead of raising.
