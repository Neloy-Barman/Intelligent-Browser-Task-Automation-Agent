# Shared run flow for the per-experiment Information Retrieval runners.

import os
import sys
import time

from evals.experiments.progress import (
    OVERWRITE_OPTION,
    STOP_OPTION,
    ExperimentIdWatcher,
    build_progress_file_path,
    build_progress_record,
    clear_progress_record,
    confirm_resume_choice,
    get_experiment,
    list_dataset_experiments,
    load_progress_record,
    resolve_experiment_id,
    save_progress_record,
    update_progress_experiment_id,
)
from evals.experiments.runner import ExperimentRunner
from evals.experiments.utils import (
    build_experiment_group_name,
    build_experiment_name,
    build_runs_file_path,
    build_split_label,
    confirm_split_overwrite,
    find_split_conflicts,
    format_time_taken,
    load_runs,
    prepare_splits,
    save_runs,
)


def _close_crew(crew):
    """Stop a crew after the user cancels the run, when one was provided."""
    if crew is None:
        return
    try:
        crew.close()
    except Exception as error:
        print(f"Cleanup warning: {error}")


def _stop(crew):
    print("Stopped. Change the split values and run again.")
    _close_crew(crew)
    sys.exit(1)


def _get_example_id(example):
    """Return the dataset example ID used to count distinct failed samples."""
    try:
        if "id" in example:
            return example["id"]
    except TypeError:
        pass
    return getattr(example, "id", str(example))


def _is_empty_output(result) -> bool:
    """Report whether a sample result contains no usable agent output."""
    if not isinstance(result, dict):
        return True
    output = result.get("agent_output")
    return output is None or str(output).strip() in ("", "None")


def _get_experiment_status(client, experiment_id, fallback_total=0):
    """Return the completed/failed/missing counts of an experiment, or None."""
    if not experiment_id:
        return None
    experiment = get_experiment(client, experiment_id)
    if experiment is None:
        return None

    repetitions = experiment.get("repetitions") or 1
    expected = (experiment.get("example_count") or 0) * repetitions
    if not expected:
        expected = fallback_total

    completed = experiment.get("successful_run_count") or 0
    failed = experiment.get("failed_run_count") or 0
    missing = experiment.get("missing_run_count")
    if missing is None:
        missing = max(expected - completed - failed, 0)

    return {
        "expected": expected,
        "completed": completed,
        "failed": failed,
        "missing": missing,
        "is_complete": bool(expected)
        and completed >= expected
        and failed == 0
        and missing == 0,
    }


def _ensure_experiment_finished(
    *,
    client,
    experiment_id,
    fallback_total,
    experiment_name,
    progress_file,
    failed_examples,
    crew,
):
    """Only finalize an experiment when Phoenix confirms every sample finished."""
    status = _get_experiment_status(client, experiment_id, fallback_total)

    print("=" * 60)
    print("EXPERIMENT STATUS")
    print("=" * 60)
    print(f"  Name: {experiment_name}")
    print(f"  Experiment: {experiment_id}")
    if status is None:
        print("  Progress: unavailable (Phoenix did not return the experiment)")
    else:
        print(
            f"  Progress: {status['completed']} / {status['expected']} completed, "
            f"{status['failed']} failed, {status['missing']} missing"
        )
    print("=" * 60)

    if status is not None and status["is_complete"] and not failed_examples:
        return status

    print("EXPERIMENT NOT FINISHED")
    print("The run stopped before every sample completed successfully.")
    print("The in-progress record was kept:")
    print(f"  {progress_file}")
    print("No runs JSON was written. Run the same command again and choose R to resume.")
    _close_crew(crew)
    raise SystemExit(1)


def _save_runs_entry(
    *,
    runs_file,
    experiment_name,
    dataset_name,
    dataset_description,
    splits,
    total_samples,
    failed_samples,
    elapsed,
    experiment_id,
    dataset_id,
):
    """Append the experiment metadata entry to its chunk runs file."""
    entry = {
        "experiment_name": experiment_name,
        "total_samples": total_samples,
        "failed_samples": failed_samples,
        "splits": list(splits) if splits else [],
        "time_taken": format_time_taken(elapsed),
        "experiment_id": experiment_id,
        "dataset_id": dataset_id,
        "experiment_description": dataset_description,
        "dataset_name": dataset_name,
    }
    runs = load_runs(runs_file)
    runs.append(entry)
    save_runs(runs_file, runs)
    print(f"Saved run metadata to {runs_file}")


def _resume_experiment(
    *,
    runner,
    record,
    progress_file,
    runs_file,
    experiment_name,
    dataset_name,
    dataset_description,
    splits,
    wrapped_task,
    state,
    crew,
):
    """Resume the incomplete experiment referenced by a progress record."""
    experiment_id = record.get("experiment_id")

    if not experiment_id:
        dataset = runner.client.datasets.get_dataset(dataset=dataset_name)
        experiment_id = resolve_experiment_id(
            runner.client,
            dataset.id,
            experiment_name,
            record.get("started_at"),
            record.get("known_experiment_ids"),
        )
        if experiment_id:
            update_progress_experiment_id(progress_file, experiment_id)

    experiment = get_experiment(runner.client, experiment_id) if experiment_id else None
    if experiment is None:
        print("In-progress record found, but its Phoenix experiment is not available.")
        print(f"  {OVERWRITE_OPTION} - Overwrite: delete the record and start fresh")
        print(f"  {STOP_OPTION} - Stop")
        while True:
            try:
                answer = (
                    input(f"Choose {OVERWRITE_OPTION} or {STOP_OPTION}: ").strip().upper()
                )
            except EOFError:
                answer = STOP_OPTION
            if answer == OVERWRITE_OPTION:
                clear_progress_record(progress_file)
                return False
            if answer == STOP_OPTION:
                print("Stopped.")
                raise SystemExit(1)
            print(f"Invalid choice. Type {OVERWRITE_OPTION} or {STOP_OPTION}.")

    choice = confirm_resume_choice(experiment, experiment_name)
    if choice == STOP_OPTION:
        print("Stopped.")
        raise SystemExit(1)
    if choice == OVERWRITE_OPTION:
        clear_progress_record(progress_file)
        return False

    print("=" * 60)
    print("EXPERIMENT RESUME STARTED")
    print(f"   Name: {experiment_name}")
    print(f"   Experiment: {experiment_id}")
    print("=" * 60)

    start_time = time.time()
    state["failed_example_ids"].clear()
    try:
        resumed = runner.resume(experiment_id=experiment_id, task=wrapped_task)
    except BaseException:
        update_progress_experiment_id(progress_file, experiment_id)
        raise
    elapsed = time.time() - start_time

    total_samples = (resumed or {}).get("example_count") or record.get(
        "total_samples", 0
    )
    dataset_id = (resumed or {}).get("dataset_id")

    _ensure_experiment_finished(
        client=runner.client,
        experiment_id=experiment_id,
        fallback_total=total_samples,
        experiment_name=experiment_name,
        progress_file=progress_file,
        failed_examples=state["failed_example_ids"],
        crew=crew,
    )

    _save_runs_entry(
        runs_file=runs_file,
        experiment_name=experiment_name,
        dataset_name=dataset_name,
        dataset_description=dataset_description,
        splits=splits,
        total_samples=total_samples,
        failed_samples=len(state["failed_example_ids"]),
        elapsed=elapsed,
        experiment_id=experiment_id,
        dataset_id=dataset_id,
    )
    clear_progress_record(progress_file)
    return True


def run_experiment(
    *,
    dataset_name,
    dataset_description,
    experiment_suffix,
    split_numbers,
    task,
    crew=None,
    results_dir="evals/results",
):
    """Run one experiment chunk, resuming an interrupted one when possible.

    Args:
        dataset_name: Phoenix dataset name.
        dataset_description: Dataset description stored in the runs entry.
        experiment_suffix: Suffix appended to the experiment/group names.
        split_numbers: Split numbers selected for this run (e.g. [5, 6, 7]).
        task: Callable taking a dataset example and returning its output.
        crew: Optional crew closed when the user stops the run.
        results_dir: Results directory relative to the project root.
    """
    splits = prepare_splits(split_numbers)
    split_label = build_split_label(splits)
    experiment_group = build_experiment_group_name(dataset_name, experiment_suffix)
    experiment_name = build_experiment_name(dataset_name, splits, experiment_suffix)
    runs_file = build_runs_file_path(
        dataset_name,
        experiment_group,
        split_label,
        results_dir,
    )
    progress_file = build_progress_file_path(
        dataset_name,
        experiment_group,
        split_label,
        results_dir,
    )

    runner = ExperimentRunner()
    state = {"failed_example_ids": set()}

    def wrapped_task(example):
        """Run one sample and re-raise failures so Phoenix retries and records them.

        A crew that swallows an LLM/browser error and returns `None` would otherwise
        be stored as a successful run with empty output, which could never be
        resumed. Raising lets Phoenix mark the run failed and retry it, and a later
        resume picks up anything that remains failed.
        """
        example_id = _get_example_id(example)
        try:
            result = task(example)
            if _is_empty_output(result):
                raise RuntimeError(
                    "Agent produced no output; the LLM or browser run likely failed."
                )
        except Exception as error:
            state["failed_example_ids"].add(example_id)
            print(f"Sample failed ({example_id}): {error}")
            raise
        state["failed_example_ids"].discard(example_id)
        return result

    # Resume an interrupted experiment before touching its completed runs.
    record = load_progress_record(progress_file)
    if record is not None:
        try:
            resumed = _resume_experiment(
                runner=runner,
                record=record,
                progress_file=progress_file,
                runs_file=runs_file,
                experiment_name=experiment_name,
                dataset_name=dataset_name,
                dataset_description=dataset_description,
                splits=splits,
                wrapped_task=wrapped_task,
                state=state,
                crew=crew,
            )
        except BaseException:
            _close_crew(crew)
            raise
        if resumed:
            return

    # Refuse to run splits that were already used in this experiment variant
    # unless the user explicitly confirms deleting the previous results.
    conflicts = find_split_conflicts(
        dataset_name,
        experiment_group,
        splits,
        results_dir,
    )
    if conflicts:
        if not confirm_split_overwrite(conflicts):
            _stop(crew)
        for conflict in conflicts:
            os.remove(conflict["path"])
            print(f"Deleted {conflict['path']}")

    dataset = runner.client.datasets.get_dataset(
        dataset=dataset_name,
        splits=splits if splits else None,
    )
    total_samples = len(dataset.examples)

    # Snapshot existing experiments so the ID watcher can identify the one this
    # run creates, even though experiment names are reused across runs.
    try:
        known_experiment_ids = [
            experiment.get("id")
            for experiment in list_dataset_experiments(runner.client, dataset.id)
        ]
    except Exception as error:
        print(f"Warning: failed to list existing experiments: {error}")
        known_experiment_ids = []

    record = build_progress_record(
        experiment_name=experiment_name,
        dataset_name=dataset_name,
        splits=splits,
        total_samples=total_samples,
        known_experiment_ids=known_experiment_ids,
    )
    save_progress_record(progress_file, record)

    watcher = ExperimentIdWatcher(
        runner.client,
        dataset.id,
        experiment_name,
        record["started_at"],
        progress_file,
        known_experiment_ids=known_experiment_ids,
    )
    watcher.start()

    print("=" * 60)
    print("EXPERIMENT STARTED")
    print(f"   Name: {experiment_name}")
    print("=" * 60)

    state["failed_example_ids"].clear()
    start_time = time.time()
    try:
        experiment = runner.run(
            dataset_name=dataset_name,
            task=wrapped_task,
            experiment_name=experiment_name,
            evaluators=None,
            splits=splits if splits else None,
            experiment_description=dataset_description,
        )
    except BaseException:
        watcher.stop()
        watcher.join(timeout=5)
        if watcher.experiment_id:
            update_progress_experiment_id(progress_file, watcher.experiment_id)
        raise
    watcher.stop()
    watcher.join(timeout=5)
    elapsed = time.time() - start_time

    experiment_id = experiment.get("experiment_id") if experiment else None
    if watcher.experiment_id:
        experiment_id = experiment_id or watcher.experiment_id
        update_progress_experiment_id(progress_file, experiment_id)

    _ensure_experiment_finished(
        client=runner.client,
        experiment_id=experiment_id,
        fallback_total=total_samples,
        experiment_name=experiment_name,
        progress_file=progress_file,
        failed_examples=state["failed_example_ids"],
        crew=crew,
    )

    print("=" * 60)
    print("EXPERIMENT FINISHED")
    print("=" * 60)
    print(f"Experiment: {experiment}")
    print("  Experiment ID:", experiment_id)
    print("  Dataset ID:", experiment.get("dataset_id") if experiment else None)

    _save_runs_entry(
        runs_file=runs_file,
        experiment_name=experiment_name,
        dataset_name=dataset_name,
        dataset_description=dataset_description,
        splits=splits,
        total_samples=total_samples,
        failed_samples=len(state["failed_example_ids"]),
        elapsed=elapsed,
        experiment_id=experiment_id,
        dataset_id=experiment.get("dataset_id") if experiment else None,
    )
    clear_progress_record(progress_file)
