# Run command: python evals/evaluators/evaluator.py

import os
import sys
from collections import Counter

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
from evals.evaluators import EVALUATORS
from evals.evaluators.utils import is_missing_output, resolve_runs_files
from evals.experiments.loader import (
    fetch_dataset_examples,
    fetch_existing_evaluations,
    fetch_experiment_runs,
    load_experiment_entries,
    prepare_evaluation_rows,
    update_runs_file,
)

# Phoenix annotator kind for evaluators that do not call an LLM.
DEFAULT_ANNOTATOR_KIND = "LLM"


def get_evaluator_config(name):
    """Return the evaluator configuration for the given name."""
    if name not in EVALUATORS:
        available = ", ".join(EVALUATORS)
        raise ValueError(f"Unknown evaluator '{name}'. Available: {available}.")
    return EVALUATORS[name]


def judge_row(row, evaluator):
    """Run an evaluator over one prepared row and return label/score/explanation."""
    eval_input = {
        key: value
        for key, value in row.items()
        if key not in ("experiment_run_id", "trace_id")
    }

    try:
        score = evaluator.evaluate(eval_input)[0]
    except Exception as error:
        print(f"[judge_row] error: {error}")
        return {
            "score": None,
            "label": None,
            "explanation": None,
            "error": str(error),
        }

    print(f"[judge_row] {score.label} | score={score.score} | " f"{score.explanation}")
    return {
        "score": score.score,
        "label": score.label,
        "explanation": score.explanation,
        "error": None,
    }


def evaluate_experiment(
    runs_file,
    count,
    evaluator_name,
    base_url=PHOENIX_BASE_URL,
):
    """Evaluate the first `count` experiments with the named evaluator.

    `count=None` evaluates every entry in the file. Already-logged evaluations
    for the same evaluator name are reused so the batch can be resumed after an
    interruption.
    """
    config = get_evaluator_config(evaluator_name)
    evaluator = config["evaluator"]
    input_fields = config["input_fields"]
    annotator_kind = config.get("annotator_kind", DEFAULT_ANNOTATOR_KIND)
    input_defaults = config.get("input_defaults", {})
    input_transforms = config.get("input_transforms", {})
    input_constants = config.get("input_constants", {})
    run_defaults = {
        column: input_defaults[field_name]
        for field_name, (source, column) in input_fields.items()
        if source == "run" and field_name in input_defaults
    }

    try:
        entries = load_experiment_entries(runs_file, count)
    except ValueError as error:
        print(error)
        return []

    client = Client(base_url=base_url)
    summaries = []

    example_columns = [
        column for source, column in input_fields.values() if source == "example"
    ]
    output_keys = [
        column for source, column in input_fields.values() if source == "run"
    ]

    print(
        f"[evaluate_experiment] evaluator: {evaluator_name}, "
        f"evaluating {len(entries)} experiment(s) from {runs_file}"
    )

    for entry in entries:
        print(
            f"[evaluate_experiment] experiment: {entry['experiment_name']} | "
            f"experiment_id={entry['experiment_id']} | "
            f"dataset_id={entry['dataset_id']}"
        )
        runs = fetch_experiment_runs(
            entry["experiment_id"],
            output_keys,
            base_url=base_url,
            defaults=run_defaults,
        )
        example_ids = {run["dataset_example_id"] for run in runs}
        examples = fetch_dataset_examples(
            entry["dataset_id"],
            example_columns,
            example_ids=example_ids,
            base_url=base_url,
        )
        rows = prepare_evaluation_rows(
            examples,
            runs,
            input_fields,
            input_transforms=input_transforms,
            input_constants=input_constants,
        )

        existing_evaluations = fetch_existing_evaluations(
            client,
            entry["experiment_id"],
            name=evaluator_name,
        )

        run_field_names = [
            field_name
            for field_name, (source, _) in input_fields.items()
            if source == "run"
        ]

        invalid_run_ids = {
            row["experiment_run_id"]
            for row in rows
            if any(
                is_missing_output(row.get(field_name)) for field_name in run_field_names
            )
        }
        if invalid_run_ids:
            print(
                f"[evaluate_experiment] found {len(invalid_run_ids)} run(s) "
                f"with missing agent output"
            )
            for run_id in list(existing_evaluations):
                if run_id in invalid_run_ids:
                    del existing_evaluations[run_id]

        results = []
        for index, row in enumerate(rows, start=1):
            missing = [
                field_name
                for field_name in run_field_names
                if is_missing_output(row.get(field_name))
            ]
            if missing:
                judgment = {
                    "score": None,
                    "label": None,
                    "explanation": None,
                    "error": f"missing agent output: {', '.join(missing)}",
                }
                client.experiments.log_evaluation(
                    experiment_run_id=row["experiment_run_id"],
                    trace_id=row["trace_id"],
                    name=evaluator_name,
                    annotator_kind=annotator_kind,
                    score=judgment["score"],
                    label=judgment["label"],
                    explanation=judgment["explanation"],
                    error=judgment["error"],
                )
                print(
                    f"[evaluate_experiment] skipped {row['experiment_run_id']} "
                    f"[{index}/{len(rows)}] {judgment['error']}"
                )
            else:
                reused = existing_evaluations.get(row["experiment_run_id"])
                if (
                    reused
                    and reused.get("label") is not None
                    and not reused.get("error")
                ):
                    judgment = reused
                    print(
                        f"[evaluate_experiment] reused "
                        f"{row['experiment_run_id']} "
                        f"[{index}/{len(rows)}] {judgment['label']}"
                    )
                else:
                    judgment = judge_row(row, evaluator)
                    client.experiments.log_evaluation(
                        experiment_run_id=row["experiment_run_id"],
                        trace_id=row["trace_id"],
                        name=evaluator_name,
                        annotator_kind=annotator_kind,
                        score=judgment["score"],
                        label=judgment["label"],
                        explanation=judgment["explanation"],
                        error=judgment["error"],
                    )
                    print(
                        f"[evaluate_experiment] logged "
                        f"{row['experiment_run_id']} "
                        f"[{index}/{len(rows)}] "
                        f"{judgment['label'] or 'error'}"
                    )

            results.append({**row, **judgment})

        label_counts = dict(
            Counter(result["label"] for result in results if result.get("label"))
        )

        # Ensure every label known to the evaluator appears, even with count 0.
        evaluator_labels = getattr(evaluator, "labels", [])
        if isinstance(evaluator_labels, dict):
            evaluator_labels = list(evaluator_labels.keys())
        for label in evaluator_labels:
            label_counts.setdefault(label, 0)

        summary = {
            "experiment_name": entry["experiment_name"],
            "evaluator_name": evaluator_name,
            "total_samples": entry["total_samples"],
            "label_counts": label_counts,
            "results": results,
        }
        summaries.append(summary)

        error_count = sum(1 for result in results if result.get("error"))
        print(
            f"[evaluate_experiment] {entry['experiment_name']}: "
            f"{label_counts} "
            f"(total {entry['total_samples']}, errors {error_count})"
        )
        for result in results:
            if result.get("error"):
                print(
                    f"[evaluate_experiment] error: "
                    f"{result['dataset_example_id']} -> {result['error']}"
                )

        update_runs_file(runs_file, summaries)

    print(f"[evaluate_experiment] returning {len(summaries)} summary(s)")
    return summaries


def evaluate_experiments(
    runs_file,
    count,
    evaluator_names,
    base_url=PHOENIX_BASE_URL,
):
    """Run several evaluators over the first `count` experiments."""
    all_summaries = []
    for evaluator_name in evaluator_names:
        summaries = evaluate_experiment(
            runs_file=runs_file,
            count=count,
            evaluator_name=evaluator_name,
            base_url=base_url,
        )
        all_summaries.extend(summaries)
    return all_summaries


def evaluate_runs(
    runs_source,
    evaluator_names,
    count=None,
    base_url=PHOENIX_BASE_URL,
):
    """Evaluate one or more runs files with the named evaluators.

    Args:
        runs_source: A folder, a runs JSON path, or a list of those. A folder
            expands to its direct chunk JSONs and skips the aggregate
            <dataset>.json.
        evaluator_names: Evaluator names to run on every file.
        count: Experiments per file; None evaluates every entry in each file.
        base_url: Phoenix base URL.

    Returns:
        Every summary produced across the files, in file order.
    """
    runs_files = resolve_runs_files(runs_source)
    all_summaries = []

    for runs_file in runs_files:
        print(f"[evaluate_runs] file: {runs_file}")
        all_summaries.extend(
            evaluate_experiments(
                runs_file=str(runs_file),
                count=count,
                evaluator_names=evaluator_names,
                base_url=base_url,
            )
        )

    print(
        f"[evaluate_runs] files: {len(runs_files)}, "
        f"summaries: {len(all_summaries)}"
    )
    return all_summaries
