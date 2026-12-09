# Experimentation Observations and Decisions

This file records observations and decisions made while running experiments
on the browser automation agent.

---

## Information Retrieval

### Dataset

- **Source**: [information_retrieval.csv](../evals/raw_eval_data/information_retrieval.csv).
- **Focus:** Navigating to different pages of the website and
  extracting relevant data to answer user queries.
- **Elements**: Contains `100` synthetic test samples divided into `10`, each holding `10` rows.

### Experiment Naming

- Split numbers are passed as a list in `main()` (e.g. `splits = [1, 2, 3]`) and
  converted to split names (`split1`, `split2`, `split3`) by `prepare_splits()` in
  `evals/experiments/utils.py`.
- Experiment names are derived from the dataset name and the prepared splits:
  `<dataset name> (<split1>, <split2>, ...)`.
- When no splits are passed, the name uses `<dataset name> (Complete Data)`.

### Output Data Collection

- **Agent Output**: final answer produced by the agent.
- **Tool Call Details with Sequence**: Ordered list of tool calls with name, arguments, output and sequence id.
- **Token Usage**: Detailed count of total tokens, prompt tokens, completion tokens and others.

### Evaluation Data Loading

- Finished experiments are evaluated from the runs metadata files under
  `evals/results/<dataset>/<experiment group>/` (e.g.
  `evals/results/Information_Retrieval/Information_Retrieval/Information_Retrieval.json`),
  which hold `experiment_id`, `dataset_id` and `splits` per run.
- `evals/evaluators/evaluator.py` fetches each experiment from Phoenix by
  `experiment_id` and joins every task run to its dataset example through
  `dataset_example_id`, so the evaluated examples are exactly the ones the
  experiment executed. Split filtering is not used for this join.
- Columns are selected with dot paths, e.g. `input.question`,
  `output.expected_answer`, `metadata.difficulty`, `output.agent_output`,
  `start_time`. Run output keys are read inside the run's `output` dict
  (e.g. `agent_output`).
- The number of experiments to evaluate is the first N entries of the runs JSON
  (`N = None` means every entry); a value outside `1..len(entries)` raises an error
  listing the available experiments instead of starting.

### LLM-as-Judge Correctness

- Phoenix's built-in `CorrectnessEvaluator` scores `input` + `output` only, so a
  custom judge was written that also receives the expected answer.
- The evaluation code is split into modules so future evaluators can be
  added without touching the runner:
  - `evals/evaluators/__init__.py` defines the `correctness_evaluator`,
    `conciseness_evaluator` and an `EVALUATORS` registry that maps evaluator
    name to the evaluator instance plus its input-field schema (which
    dataset/run columns feed each prompt placeholder). It imports
    `CORRECTNESS_PROMPT` and the stored temperature from
    `config/evals/evaluators/correctness.py`, which fetches the
    `correctness-evaluator` Phoenix prompt (tag `dev`) and raises when the
    prompt cannot be loaded.
  - `evals/evaluators/utils.py` holds shared evaluator helpers
    (`is_missing_output()`).
  - `evals/experiments/loader.py` handles Phoenix data loading and the runs JSON
    persistence.
  - `evals/evaluators/evaluator.py` is the generic runner that owns
    `get_evaluator_config()`, `judge_row()`, `evaluate_experiment()` and
    `evaluate_experiments()`, and uses the registry and loader to evaluate any
    registered evaluator.
- The `correctness` evaluator is a custom `ClassificationEvaluator` configured in
  `evals/evaluators/__init__.py`, wired to the shared `decision_llm` from
  `llm_providers/decision_llm_provider.py`, with
  `choices={"incorrect": 0, "correct": 1}` and explanations enabled, so the LLM
  only picks a label instead of producing free-form JSON to parse.
- The `conciseness` evaluator is Phoenix's built-in
  `phoenix.evals.metrics.ConcisenessEvaluator`, which receives the user query
  (`input`) and the agent output (`output`).
- Inputs per row: the user query, the expected answer from the dataset, and the
  agent output from the experiment run.
- `judge_row()` maps the returned `Score` to label, score (`1`/`0`) and
  explanation; a failed call is turned into an error entry so the batch keeps
  going.
- Before calling the judge, `evaluate_experiment()` queries Phoenix for
  existing evaluations with the same evaluator name via
  `fetch_existing_evaluations()`. Runs that already have a non-error evaluation
  are reused, skipping the LLM call. This makes the batch resumable after an
  interruption.
- Runs whose agent output (any run-sourced evaluator input) is missing or
  invalid are skipped by the judge and counted as errors, with the example id
  recorded in the `errors` list. Invalid values are Python `None`, the string
  `"None"`, the empty string `""` and whitespace-only strings. Any stale
  Phoenix evaluation already logged for such a run is overwritten with the
  error so it is not reused on the next run.
- After each experiment finishes, `update_runs_file()` rewrites the runs JSON
  so the `evaluation` summary is persisted incrementally, even if every run was
  reused from Phoenix. Each evaluator entry contains label counts, an `errors`
  list with `example_id` and `error` for failed rows, and no redundant `total`
  because `total_samples` is already stored at the experiment level.
- Results are logged to Phoenix through `client.experiments.log_evaluation` with
  the evaluator's `annotator_kind` (`"LLM"` by default, `"CODE"` for the
  code-based evaluators) and the run's `trace_id`, so they appear on the
  experiment run and its trace.
- `DecisionModel` was rejected for this setup: the installed Phoenix adapter
  requires `openai>=3.26.0` with a `decisions` resource (installed `openai` is
  `2.54.0` and has no `decisions` attribute) and calls a hosted `/v1/decisions`
  API that LM Studio does not serve.

### Code-Based Conciseness Tool Evaluators

- The information retrieval task returns a nested `conciseness_tool` dict with
  `called`, `call_count` and `is_last`, so these are evaluated with plain Python
  instead of an LLM judge.
- `evals/evaluators/conciseness_tool.py` defines three `create_evaluator`
  evaluators with `kind="code"`, registered in `EVALUATORS` with
  `annotator_kind="CODE"`:
  - `conciseness_tool_called` -> `called` / `not_called`.
  - `conciseness_tool_call_count` -> `not_called` / `called_once` /
    `called_multiple` (two or more calls).
  - `conciseness_tool_is_last` -> `is_last` / `not_last` / `not_called`.
- A missing or malformed summary is normalized to a not-called summary, so old
  experiments or failed samples are labelled `not_called` instead of aborting
  the batch. The registry entry declares `input_defaults={"conciseness_tool": {}}`
  and `fetch_experiment_runs()` applies it only when the run output omits the
  key; runs with a genuinely empty summary are not treated as errors.
- `call_count` keeps the exact number as its numeric score (0, 1, 2, ...) while
  its label is bucketed, so the raw average stays available in Phoenix.
- Each evaluator declares `labels`, so `update_runs_file()` still zero-fills
  labels that did not occur and the chart keeps a stable set of bars.

### Visualization

- The chart is built only from a runs JSON path; experiment name, total sample
  count, evaluator names, labels and error counts are all derived from the file.
- `evals/visualizations/loader.py` accepts either a single experiment object or
  a list of chunks. It sums `total_samples` across chunks and adds each
  evaluator's label counts, counting `errors` by array length.
- Labels are sorted alphabetically. The first label uses the solid hue, the next
  labels get progressively darker shades, and `Errors` always uses a light shade.
  This keeps the chart deterministic without hard-coding evaluator names.
- X-axis labels are measured with `TextPath`; any label wider than its tick slot
  is split onto two balanced lines (at a space when possible, otherwise at the
  best character position), so neighbouring labels do not overlap.
- The figure is `11 x 7.2` inches with the axes bottom at `0.20`, and the group
  heading underline/title sit at `-0.175` / `-0.21` axes units, leaving separate
  room for wrapped labels, headings and bars.
- The chart is rendered with matplotlib primitives (rounded card, grouped bars,
  group headings, percentage tiles).
- The legend sits above the plot, left aligned, horizontal, with up to four
  entries per row and no legend title, so the plot area stays clear and the bars
  are taller (y-axis headroom `total * 1.18`).
- `evals/visualizations/visualizer.py` exposes `visualize_runs(runs_source,
  label_names=None)` and returns one chart: a single JSON file is saved to
  `<file folder>/visualizations/<file stem>_bar_chart.png`, while a folder or two
  or more JSON files are combined into one collective chart saved to
  `<folder>/visualizations/<folder name>_bar_chart.png`.
- Chart names can be customized through the optional `label_names` dictionary:
  level labels via a flat `{stored_label: display_label}` or nested
  `{evaluator_name: {stored_label: display_label}}` mapping, evaluator/group
  names via the reserved `"evaluator_names": {evaluator_name: display_name}`
  entry, the level shown in each top percentage tile via the reserved
  `"tile_labels": {evaluator_name: stored_label}` entry, and the top-left
  header via the reserved `"header": {"title": ..., "subtitle": ...}` entry
  (both lines accept `{experiment}` and `{total}` placeholders). Unmapped names
  fall back to the previous prettified labels, the default header, and the first
  sorted tile label.
- Per-experiment runners live under `evals/visualizations/runners/` and pass the
  folder or a list of JSON paths; the Conciseness Tool Added runner carries a
  dummy `LABEL_NAMES` dictionary.

### Evaluation Report

- Results are recorded in `docs/EVALUATION_REPORT.md` as one block per
  experiment. The experiment name cell spans the whole block, and every
  evaluator sits side by side in its own three columns: the evaluator heading,
  its levels (`Correct`/`Incorrect`/`Errors`, `Concise`/`Verbose`/`Errors`) and
  their counts on the next row.
- A single aggregate chart spans all level columns at the bottom of the block,
  because the rendered chart already contains every evaluator.
- The table is written as HTML so the experiment name can span rows and each
  evaluator heading can span its level columns; plain Markdown tables cannot
  merge cells.

### Information Retrieval (split1)

- **Total Samples**: 10
- **Splits**: 1
- **Total Runtime**: 29 minutes 2 seconds
- **Failed Runs**: 1
