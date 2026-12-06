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

- Finished experiments are evaluated from the runs metadata files in
  `evals/results/`.
  (e.g. `Information_Retrieval_runs.json`), which hold `experiment_id`, `dataset_id`
  and `splits` per run.
- `evals/evaluators/evaluator.py` fetches each experiment from Phoenix by
  `experiment_id` and joins every task run to its dataset example through
  `dataset_example_id`, so the evaluated examples are exactly the ones the
  experiment executed. Split filtering is not used for this join.
- Columns are selected with dot paths, e.g. `input.question`,
  `output.expected_answer`, `metadata.difficulty`, `output.agent_output`,
  `start_time`. Run output keys are read inside the run's `output` dict
  (e.g. `agent_output`).
- The number of experiments to evaluate is the first N entries of the runs JSON;
  a value outside `1..len(entries)` raises an error listing the available
  experiments instead of starting.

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
  `annotator_kind="LLM"` and the run's `trace_id`, so they appear on the
  experiment run and its trace.
- `DecisionModel` was rejected for this setup: the installed Phoenix adapter
  requires `openai>=3.26.0` with a `decisions` resource (installed `openai` is
  `2.54.0` and has no `decisions` attribute) and calls a hosted `/v1/decisions`
  API that LM Studio does not serve.

### Visualization

- The chart is built only from a runs JSON path; experiment name, total sample
  count, evaluator names, labels and error counts are all derived from the file.
- `evals/visualizations/loader.py` accepts either a single experiment object or
  a list of chunks. It sums `total_samples` across chunks and adds each
  evaluator's label counts, counting `errors` by array length.
- Labels are sorted alphabetically. The first label uses the solid hue, the next
  labels get progressively darker shades, and `Errors` always uses a light shade.
  This keeps the chart deterministic without hard-coding evaluator names.
- The chart is rendered with matplotlib primitives (rounded card, grouped bars,
  group headings, legend and percentage tiles) and saved to
  `evals/results/visualizations/<experiment>_bar_chart.png`.
- `evals/visualizations/visualizer.py` exposes `visualize_runs(runs_file)`;
  per-experiment runners live under `evals/visualizations/runners/` and pass
  only the JSON path.

### Information Retrieval (split1)

- **Total Samples**: 10
- **Splits**: 1
- **Total Runtime**: 29 minutes 2 seconds
- **Failed Runs**: 1
