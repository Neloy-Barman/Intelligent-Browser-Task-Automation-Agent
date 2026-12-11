# Run command: python evals/experiments/loader.py

import json
import os
import sys

sys.path.insert(
    0,
    os.path.abspath(
        os.path.join(
            os.path.dirname(__file__),
            "..",
            "..",
        ),
    ),
)

from phoenix.client import Client

from config.eval_config import PHOENIX_BASE_URL


def get_column_value(record, column):
    """Read a dot-path column (e.g. "input.question") from a nested dict."""
    value = record
    for part in column.split("."):
        if not isinstance(value, dict) or part not in value:
            raise KeyError(f"Column '{column}' not found: missing '{part}'")
        value = value[part]

    text = str(value)
    if len(text) > 80:
        text = text[:80] + "..."
    print(f"[get_column_value] {column} -> {text}")
    return value


def shorten_record(record, limit=160):
    """Copy a record with long values cut short for console output."""
    short = {}
    for key, value in record.items():
        text = str(value)
        if len(text) > limit:
            text = text[:limit] + "..."
        short[key] = text
    return short


def get_value(obj, key, default=None):
    """Read a value by key from a dict or attribute from any other object."""
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def fetch_existing_evaluations(
    client,
    experiment_id,
    name,
):
    """Return a dict of experiment_run_id -> evaluation result for the given name."""
    experiment = client.experiments.get_experiment(experiment_id=experiment_id)
    existing = {}

    for evaluation in experiment.get("evaluation_runs", []):
        if get_value(evaluation, "name") != name:
            continue

        run_id = get_value(evaluation, "experiment_run_id")
        result = get_value(evaluation, "result")
        if result is None:
            continue

        # result can be a single evaluation or a sequence of evaluations
        if isinstance(result, (list, tuple)):
            result = result[0] if result else None
        if result is None:
            continue

        existing[run_id] = {
            "score": get_value(result, "score"),
            "label": get_value(result, "label"),
            "explanation": get_value(result, "explanation"),
            "error": get_value(evaluation, "error"),
        }

    print(
        f"[fetch_existing_evaluations] experiment: {experiment_id}, "
        f"name: {name}, found: {len(existing)}"
    )
    return existing


def load_experiment_entries(runs_file, count=None):
    """Return the first `count` experiment entries from a runs JSON file.

    When `count` is None, every entry in the file is returned.
    """
    with open(runs_file, "r", encoding="utf-8") as file:
        entries = json.load(file)

    print(f"[load_experiment_entries] file: {runs_file}")
    print(
        f"[load_experiment_entries] requested: "
        f"{'all' if count is None else count}, available: {len(entries)}"
    )

    if count is None:
        selected = entries
    else:
        if count < 1 or count > len(entries):
            names = ", ".join(entry["experiment_name"] for entry in entries)
            raise ValueError(
                f"Cannot evaluate {count} experiment(s): '{runs_file}' contains "
                f"{len(entries)} ({names})."
            )
        selected = entries[:count]

    print(
        "[load_experiment_entries] selected: "
        + ", ".join(entry["experiment_name"] for entry in selected)
    )
    return selected


def fetch_dataset_examples(
    dataset_id,
    columns,
    example_ids=None,
    base_url=PHOENIX_BASE_URL,
):
    """Fetch dataset examples with only the requested columns.

    If `example_ids` is provided, only examples whose id is in the set are kept.
    """
    client = Client(base_url=base_url)
    dataset = client.datasets.get_dataset(dataset=dataset_id)

    examples = []
    total = 0
    for example in dataset.examples:
        total += 1
        if example_ids is not None and example["id"] not in example_ids:
            continue
        row = {"id": example["id"]}
        for column in columns:
            row[column] = get_column_value(example, column)
        examples.append(row)

    print(
        f"[fetch_dataset_examples] dataset: {dataset_id}, "
        f"columns: {', '.join(columns)}, "
        f"examples: {len(examples)} (filtered from {total})"
    )
    if examples:
        print(f"[fetch_dataset_examples] first: {shorten_record(examples[0])}")
    return examples


def fetch_experiment_runs(
    experiment_id,
    output_keys,
    base_url=PHOENIX_BASE_URL,
    defaults=None,
):
    """Fetch experiment task runs with only the requested output keys.

    `defaults` maps an output key to the value used when the run output does not
    contain it. Keys without a default still raise a KeyError.
    """
    client = Client(base_url=base_url)
    experiment = client.experiments.get_experiment(experiment_id=experiment_id)

    runs = []
    for run in experiment["task_runs"]:
        row = {
            "experiment_run_id": run["id"],
            "dataset_example_id": run["dataset_example_id"],
            "trace_id": run.get("trace_id"),
        }
        for key in output_keys:
            try:
                row[key] = get_column_value(run["output"], key)
            except KeyError:
                if defaults is None or key not in defaults:
                    raise
                row[key] = defaults[key]
                print(
                    f"[fetch_experiment_runs] {key} missing, using default "
                    f"{defaults[key]!r}"
                )
        runs.append(row)

    print(
        f"[fetch_experiment_runs] experiment: {experiment_id}, "
        f"output keys: {', '.join(output_keys)}, runs: {len(runs)}"
    )
    if runs:
        print(f"[fetch_experiment_runs] first: {shorten_record(runs[0])}")
    return runs


def prepare_evaluation_rows(
    examples,
    runs,
    input_fields,
    input_transforms=None,
    input_constants=None,
):
    """Pair every run with its dataset example into judge input rows.

    `input_fields` maps an evaluator input name to a (source, column) tuple:
    source is "example" (dataset example) or "run" (run output).
    `input_transforms` maps an input name to a callable applied to its value.
    `input_constants` maps an input name to a fixed value, or to a zero-argument
    callable that produces it.
    """
    examples_by_id = {example["id"]: example for example in examples}
    input_transforms = input_transforms or {}
    input_constants = input_constants or {}

    rows = []
    for run in runs:
        example = examples_by_id.get(run["dataset_example_id"])
        if example is None:
            raise KeyError(
                f"Dataset example '{run['dataset_example_id']}' was not found."
            )

        row = {
            "experiment_run_id": run["experiment_run_id"],
            "dataset_example_id": run["dataset_example_id"],
            "trace_id": run["trace_id"],
        }
        for field_name, (source, column) in input_fields.items():
            value = example[column] if source == "example" else run[column]
            transform = input_transforms.get(field_name)
            row[field_name] = transform(value) if transform else value
        for field_name, value in input_constants.items():
            row[field_name] = value() if callable(value) else value
        rows.append(row)

    print(
        f"[prepare_evaluation_rows] runs: {len(runs)}, "
        f"examples: {len(examples)}, rows: {len(rows)}"
    )
    if rows:
        print(f"[prepare_evaluation_rows] first: {shorten_record(rows[0])}")
    return rows


def update_runs_file(runs_file, summaries):
    """Write evaluation summaries back into the runs JSON file.

    Each evaluated experiment gets an `evaluation` list shaped like:
    [
        {
            "<evaluator_name>": {
                "<label>": N,
                "<label>": M,
                "errors": [
                    {"example_id": "<id>", "error": "<message>"},
                    ...
                ]
            }
        }
    ]
    """
    with open(runs_file, "r", encoding="utf-8") as file:
        entries = json.load(file)

    summaries_by_name = {summary["experiment_name"]: summary for summary in summaries}
    updated = 0

    for entry in entries:
        summary = summaries_by_name.get(entry["experiment_name"])
        if summary is None:
            continue

        evaluator_name = summary["evaluator_name"]
        errors = [
            {
                "example_id": result["dataset_example_id"],
                "error": result["error"],
            }
            for result in summary["results"]
            if result.get("error")
        ]
        evaluation = {
            evaluator_name: {
                **summary["label_counts"],
                "errors": errors,
            }
        }

        existing = entry.get("evaluation")
        if isinstance(existing, list):
            for index, item in enumerate(existing):
                if isinstance(item, dict) and evaluator_name in item:
                    existing[index] = evaluation
                    break
            else:
                existing.append(evaluation)
        else:
            entry["evaluation"] = [evaluation]

        updated += 1

    with open(runs_file, "w", encoding="utf-8") as file:
        json.dump(entries, file, indent=2)
        file.write("\n")

    print(f"[update_runs_file] updated {updated} experiment(s) in {runs_file}")
