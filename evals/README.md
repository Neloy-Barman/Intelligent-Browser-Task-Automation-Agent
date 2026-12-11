# LLM-as-Judge Evaluation

This folder runs LLM-as-Judge evaluations over completed Phoenix experiments.

## Files

| File                                                     | Purpose                                                                                                                                                         |
| -------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `evaluators/__init__.py`                                 | Evaluator definitions. Imports the prompt variables from `templates/`, builds the `correctness` and `conciseness` evaluators with the shared `decision_llm`, registers the code-based conciseness tool evaluators, and exposes the `EVALUATORS` registry. |
| `evaluators/conciseness_tool.py`                         | Code-based evaluators over the agent's nested `conciseness_tool` output: `conciseness_tool_called`, `conciseness_tool_call_count` and `conciseness_tool_is_last`, built with `create_evaluator(kind="code")`. |
| `evaluators/tool_selection.py`                           | Input helpers for the `tool_selection` judge: `format_tool_selection()` turns a run's `tool_calls_sequence` into a numbered tool list, and `get_available_tools()` returns the generated tool snapshot. |
| `evaluators/runners/dump_available_tools.py`             | One-off generator that builds the browser agent's real tool list (`FileReadTool`, `prompt_user_input`, Playwright MCP tools) and writes `config/evals/evaluators/available_tools.txt`. |
| `evaluators/utils.py`                                    | Shared evaluator helpers: `is_missing_output()`.                                                                                                               |
| `evaluators/templates/`                                  | Prompt template modules, e.g. `correctness.py` exposing `CORRECTNESS_PROMPT`.                                                                                   |
| `evaluators/evaluator.py`                                | Reusable evaluation orchestrator: `get_evaluator_config()`, `judge_row()`, `evaluate_experiment()`, `evaluate_experiments()` and `evaluate_runs()`. Reuses existing Phoenix evaluations, judges missing runs, logs new scores, and updates the JSON after every experiment. |
| `evaluators/runners/`                                    | Per-task evaluation runner scripts.                                                                                                                            |
| `evaluators/runners/Information_Retrieval/Information_Retrieval/information_retrieval_eval.py` | Runner for the Information Retrieval experiment: evaluates the chunks of the `Information_Retrieval` experiment folder (`evals/results/Information_Retrieval/Information_Retrieval`, every chunk JSON, aggregate skipped) with the `correctness` judge, or a given list of JSON paths. |
| `evaluators/runners/Information_Retrieval/Information_Retrieval_Conciseness_Tool_Added/information_retrieval_conciseness_tool_eval.py` | Runner for the conciseness tool experiment: evaluates the `conciseness_tool_*` code-based evaluators over the `Information_Retrieval_Conciseness_Tool_Added` experiment folder (`evals/results/Information_Retrieval/Information_Retrieval_Conciseness_Tool_Added`, every chunk JSON, aggregate skipped). |
| `visualizations/loader.py`                               | Loads a runs source (folder/file/list), sums `total_samples` across all chunks, and aggregates every evaluator's label counts plus `errors`.                                          |
| `visualizations/chart.py`                                | Renders the dark dashboard bar chart from the aggregated data and saves it as a PNG; accepts an optional `label_names` mapping so evaluator names and level names can be customized (defaults to the prettified stored names). |
| `visualizations/visualizer.py`                           | Orchestrator: `visualize_runs(runs_source, label_names=None)` resolves a runs source and returns one chart; a single JSON renders only that file, while a folder or two or more JSON files render one collective chart in `<folder>/visualizations/<folder name>_bar_chart.png`. |
| `visualizations/runners/Information_Retrieval/Information_Retrieval/information_retrieval_vis.py` | Runner for the Information Retrieval visualization: `visualize_runs()` over the whole `Information_Retrieval` experiment folder (one collective chart across all chunk JSONs, aggregate skipped) or a list of JSON paths (one collective chart). |
| `visualizations/runners/Information_Retrieval/Information_Retrieval_Conciseness_Tool_Added/information_retrieval_conciseness_tool_vis.py` | Runner for the conciseness tool experiment visualization: `visualize_runs()` over the `Information_Retrieval_Conciseness_Tool_Added` experiment folder (one collective chart across all chunk JSONs, aggregate skipped) or a list of JSON paths (one collective chart). |
| `experiments/loader.py`                                  | Data loading helpers and Phoenix querying. Reads the runs JSON, fetches experiments/runs/examples from Phoenix, queries existing evaluations, builds judge input rows, and persists results back to the JSON file. |
| `experiments/runner.py`                                  | Dynamic Phoenix experiment runner. `run()` creates a new experiment; `resume()` calls Phoenix's native `resume_experiment()` to re-run only the missing or failed samples of an existing experiment. |
| `experiments/progress.py`                                | In-progress experiment records (`<results>/<dataset>/<experiment group>/in_progress/<split label>.json`), experiment lookup, the background experiment-ID watcher, and the `R`/`O`/`S` resume prompt. |
| `experiments/experiment_flow.py`                         | Shared `run_experiment()` flow for the per-experiment runners: resume detection, split-conflict handling, experiment-ID tracking, the run itself and runs-metadata persistence. |
| `experiments/recover_experiment.py`                      | Recovery tool for runs that started before progress tracking: lists dataset experiments, writes the chosen experiment's `in_progress` record and prints the runner to execute. |
| `experiments/runners/Information_Retrieval/`             | Per-experiment Information Retrieval runners (plain, Conciseness Tool, Conciseness Agent), each defining its `task()` and delegating to `run_experiment()`. |

## Resume an interrupted experiment run

Each experiment chunk writes a progress record before it starts:

```
evals/results/<dataset>/<experiment group>/in_progress/<split label>.json
```

The record holds the experiment name, split list, start time, total samples and the IDs of experiments that already existed. A background watcher stores the new Phoenix experiment ID in the record as soon as Phoenix creates the experiment, so an interrupted run keeps its ID.

Run the same experiment runner again and it detects the record, shows the experiment's completed/total progress, and offers:

| Choice | Action |
| --- | --- |
| `R` | Resume the same Phoenix experiment through `client.experiments.resume_experiment(experiment_id=...)`; only missing or failed samples are run. |
| `O` | Overwrite: delete the record and continue with the normal new-experiment flow (including the split-conflict prompt). |
| `S` | Stop, so the split selection can be changed. |

The record is removed only when the run actually finishes. After both a new run and a resume, the flow compares Phoenix's successful/failed/missing counts against the expected sample count; if anything is still missing or failed, it keeps the record, writes no runs JSON and exits with status `1`, so the same command can be rerun and resumed with `R`. A stopped run therefore never looks complete. Records under `in_progress/` are git-ignored and are not treated as completed chunks by the split-conflict check.

A sample that raises an exception or returns an empty/`"None"` agent output is reported to Phoenix as a failed run, so Phoenix retries it and a later `R` re-runs it. Previously such samples were stored as successful empty runs and could not be resumed.

To adopt an experiment that started before this tracking existed, run:

```bash
python evals/experiments/recover_experiment.py
```

It lists the dataset's experiments with their completed/total counts, writes the matching `in_progress` record for the chosen one, and prints the runner to execute (then choose `R`).

## What it evaluates

The current setup supports seven evaluators:

| Evaluator | Input fields | Description |
|---|---|---|
| `correctness` | `query` (dataset `input.question`), `expected_answer` (dataset `output.expected_answer`), `agent_output` (run `agent_output`) | Custom judge. Labels the run `correct` or `incorrect`. |
| `conciseness` | `input` (dataset `input.question`), `output` (run `agent_output`) | Phoenix built-in `ConcisenessEvaluator`. Judges how concise the agent output is. |
| `tool_selection` | `input` (dataset `input.question`), `tool_selection` (run `tool_calls_sequence`, formatted), `available_tools` (generated agent tool snapshot) | Phoenix built-in `ToolSelectionEvaluator`. Labels the run `correct` or `incorrect`. |
| `tool_invocation` | same inputs as `tool_selection` | Phoenix built-in `ToolInvocationEvaluator`. Judges argument validity, formatting and safety instead of which tool was chosen. Labels the run `correct` or `incorrect`. |
| `conciseness_tool_called` | `conciseness_tool` (run `conciseness_tool`) | Code-based. Labels the run `called` or `not_called`. |
| `conciseness_tool_call_count` | `conciseness_tool` (run `conciseness_tool`) | Code-based. Labels the run `not_called`, `called_once` or `called_multiple`; the exact count is stored as the score. |
| `conciseness_tool_is_last` | `conciseness_tool` (run `conciseness_tool`) | Code-based. Labels the run `is_last`, `not_last` or `not_called`. |

### Inputs derived at evaluation time

A registry entry can derive inputs instead of reading one run column:

- `input_transforms` maps an input name to a callable applied to its value.
- `input_constants` maps an input name to a fixed value, or to a zero-argument callable.

`tool_selection` and `tool_invocation` use both. Their `tool_selection` input
reads the run's `tool_calls_sequence` and renders it as numbered calls
(`1. browser_navigate({"url": "..."})`, arguments capped at 400 characters), and
their `available_tools` input comes from the generated snapshot at
`config/evals/evaluators/available_tools.txt`. A run without a recorded sequence
is rendered as `No tool was called.`

Regenerate the snapshot whenever the agent's tools change:

```bash
python evals/evaluators/runners/dump_available_tools.py
```

It writes the tool names exactly as the model sees them (CrewAI's sanitized
names, e.g. `read_a_files_content`), which is also how they appear in
`tool_calls_sequence`.

Run the judge over an experiment folder by adding its name to an existing
runner's `EVALUATOR_NAMES` (for example
`evaluators/runners/Information_Retrieval/Information_Retrieval/information_retrieval_eval.py`):

```python
EVALUATOR_NAMES = [
    "tool_selection",
]
```

```bash
python evals/evaluators/runners/Information_Retrieval/Information_Retrieval/information_retrieval_eval.py
```

```python
from evals.evaluators.evaluator import evaluate_runs

summaries = evaluate_runs(
    runs_source="evals/results/Information_Retrieval/Information_Retrieval",
    evaluator_names=["tool_selection"],
)
```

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
    runs_file="evals/results/Information_Retrieval/Information_Retrieval_Conciseness_Tool_Added/split1_split2.json",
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
| `evaluator_name` | `str` | Name of a registered evaluator in `evals/evaluators/` (`EVALUATORS`): `"correctness"`, `"conciseness"`, `"tool_selection"`, `"tool_invocation"`, `"conciseness_tool_called"`, `"conciseness_tool_call_count"` or `"conciseness_tool_is_last"`.  |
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

A folder produces **one collective chart** across all its chunk JSONs. A single
JSON produces a chart for only that file. Two or more JSON files produce one
collective chart across those files. This applies to every experiment runner.

```python
from evals.visualizations import visualize_runs

# Folder: one collective chart named after the folder.
visualize_runs("evals/results/Information_Retrieval/Information_Retrieval")

# Multiple files: one collective chart.
visualize_runs(
    [
        "evals/results/Information_Retrieval/Information_Retrieval/split1.json",
        "evals/results/Information_Retrieval/Information_Retrieval/split4_split5_split6.json",
    ]
)

# One file: a chart for only that file.
visualize_runs(
    "evals/results/Information_Retrieval/Information_Retrieval/split1.json"
)
```

What it does dynamically:

- Resolves the runs source into chunk JSONs (a folder expands to its direct chunk JSONs, skipping the aggregate).
- Combines every entry from every resolved JSON (single object or list).
- Sums `total_samples` across all combined entries.
- Aggregates each evaluator's label counts and `errors` arrays across all combined entries.
- Uses `dataset_name` as the chart title, one hue per evaluator, labels sorted alphabetically (first = solid hue, next = darker), and a light bar for errors.
- Measures each x-axis label and wraps it onto two balanced lines when it would overlap its neighbour, so long names stay readable.
- Sizes the figure and axes so wrapped labels, group headings and bars each get their own vertical space.
- Writes one PNG:
  - Single JSON file: `<file folder>/visualizations/<file stem>_bar_chart.png`.
  - Folder or multiple JSON files in one folder: `<folder>/visualizations/<folder name>_bar_chart.png`.

### Custom chart names

Pass an optional `label_names` dictionary to rename the header, the
evaluator/group names, the top-tile highlights and the level names. Without it,
the defaults are used.

```python
from evals.visualizations import visualize_runs

# Level names only, flat: applies to every evaluator.
visualize_runs(runs_source, label_names={"not_called": "Not called"})

# Level names per evaluator.
visualize_runs(
    runs_source,
    label_names={
        "conciseness_tool_called": {
            "called": "Called",
            "not_called": "Not called",
        },
    },
)

# Everything together: header, evaluator names, tile highlights and levels.
visualize_runs(
    runs_source,
    label_names={
        "header": {
            "title": "Conciseness Tool Evaluation",
            "subtitle": "{experiment} — {total} runs",
        },
        "evaluator_names": {
            "conciseness_tool_called": "Tool Called",
            "conciseness_tool_call_count": "Call Count",
            "conciseness_tool_is_last": "Is Last",
        },
        "tile_labels": {
            "conciseness_tool_called": "not_called",
            "conciseness_tool_call_count": "called_once",
        },
        "conciseness_tool_called": {
            "called": "Called",
            "not_called": "Not called",
        },
    },
)
```

Resolution order per level: nested evaluator mapping, then flat mapping, then
the default pretty label. Evaluator names come from the reserved
`evaluator_names` key and feed both the legend entries and the group headings.
The reserved `tile_labels` key selects which level each top percentage tile
highlights, by stored label or by resolved display name; without it the first
(sorted) label is used. The reserved `header` key overrides the top-left title
and subtitle; both accept `{experiment}` and `{total}` placeholders. The
resolved level names are used for the x-axis ticks and the percentage tiles. A
dummy mapping ships in
`visualizations/runners/Information_Retrieval/Information_Retrieval_Conciseness_Tool_Added/information_retrieval_conciseness_tool_vis.py`.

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

   Optional registry keys: `input_transforms` (callables applied to a field
   value), `input_constants` (fixed values or zero-argument callables),
   `input_defaults` (fallback when a run field is missing) and `annotator_kind`
   (`"CODE"` for evaluators that do not call an LLM).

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
