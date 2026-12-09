# In-progress experiment tracking and Phoenix-backed resume helpers.

import json
import os
import threading
from datetime import datetime, timezone

from evals.experiments.utils import build_experiment_group_dir, slugify_name

IN_PROGRESS_DIR_NAME = "in_progress"
RESUME_OPTION = "R"
OVERWRITE_OPTION = "O"
STOP_OPTION = "S"


def build_progress_file_path(
    dataset_name: str,
    experiment_group: str,
    split_label: str,
    results_dir="evals/results",
) -> str:
    """Return the progress record path of an experiment chunk.

    Layout: <results_dir>/<dataset>/<experiment group>/in_progress/<split label>.json
    """
    return os.path.join(
        build_experiment_group_dir(dataset_name, experiment_group, results_dir),
        IN_PROGRESS_DIR_NAME,
        f"{slugify_name(split_label)}.json",
    )


def build_progress_record(
    *,
    experiment_name: str,
    dataset_name: str,
    splits,
    total_samples: int = 0,
    experiment_id=None,
    started_at=None,
    known_experiment_ids=None,
) -> dict:
    """Build the record written before an experiment starts, so it can be resumed."""
    return {
        "experiment_name": experiment_name,
        "experiment_id": experiment_id,
        "dataset_name": dataset_name,
        "splits": list(splits or []),
        "started_at": started_at or datetime.now(timezone.utc).isoformat(),
        "total_samples": total_samples,
        "known_experiment_ids": list(known_experiment_ids or []),
    }


def load_progress_record(progress_file):
    """Load an in-progress record, or return None when it does not exist."""
    if not os.path.exists(progress_file):
        return None
    try:
        with open(progress_file, "r", encoding="utf-8") as file:
            record = json.load(file)
        return record if isinstance(record, dict) else None
    except Exception as error:
        print(f"Warning: failed to load progress record {progress_file}: {error}")
        return None


def save_progress_record(progress_file, record):
    """Write a progress record atomically, creating its folders when missing."""
    os.makedirs(os.path.dirname(os.path.abspath(progress_file)), exist_ok=True)
    temporary_file = f"{progress_file}.tmp"
    with open(temporary_file, "w", encoding="utf-8") as file:
        json.dump(record, file, indent=2)
    os.replace(temporary_file, progress_file)


def update_progress_experiment_id(progress_file, experiment_id):
    """Store the Phoenix experiment ID in an existing progress record."""
    record = load_progress_record(progress_file)
    if record is None or record.get("experiment_id") == experiment_id:
        return
    record["experiment_id"] = experiment_id
    save_progress_record(progress_file, record)


def clear_progress_record(progress_file):
    """Delete the progress record of a finished or discarded experiment."""
    if os.path.exists(progress_file):
        os.remove(progress_file)


def parse_timestamp(value):
    """Parse an ISO timestamp from Phoenix, returning None when it is invalid."""
    if not value:
        return None
    try:
        text = str(value).replace("Z", "+00:00")
        parsed = datetime.fromisoformat(text)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed
    except ValueError:
        return None


def list_dataset_experiments(client, dataset_id: str, limit: int = 50) -> list:
    """Return every experiment of a dataset (newest first), handling pagination."""
    experiments = []
    cursor = None
    while True:
        params = {"limit": limit}
        if cursor:
            params["cursor"] = cursor
        response = client._client.get(
            f"v1/datasets/{dataset_id}/experiments",
            params=params,
            timeout=30,
        )
        response.raise_for_status()
        body = response.json()
        experiments.extend(body.get("data") or [])
        cursor = body.get("next_cursor")
        if not cursor:
            return experiments


def find_experiment(experiments, experiment_name: str, started_at=None, known_experiment_ids=None):
    """Find the newest experiment with a name, skipping the ones that already existed.

    `known_experiment_ids` are the experiments present before a run started, so the
    one created by that run is identified even when experiment names are reused.
    """
    known = set(known_experiment_ids or [])
    started = parse_timestamp(started_at)
    for experiment in experiments:
        if experiment.get("name") != experiment_name:
            continue
        if experiment.get("id") in known:
            continue
        if not known and started is not None:
            created = parse_timestamp(experiment.get("created_at"))
            if created is not None and created < started:
                continue
        return experiment
    return None


def resolve_experiment_id(
    client,
    dataset_id: str,
    experiment_name: str,
    started_at=None,
    known_experiment_ids=None,
):
    """Resolve an experiment ID by name (and creation time) for a dataset."""
    experiments = list_dataset_experiments(client, dataset_id)
    match = find_experiment(
        experiments,
        experiment_name,
        started_at,
        known_experiment_ids,
    )
    return match.get("id") if match else None


def get_experiment(client, experiment_id):
    """Return the Phoenix experiment record (with run counts), or None if missing."""
    try:
        return client.experiments.get(experiment_id=experiment_id)
    except ValueError:
        return None


def describe_experiment(experiment) -> str:
    """Format the completed/total progress of an experiment record."""
    total = experiment.get("example_count") or 0
    completed = experiment.get("successful_run_count") or 0
    missing = experiment.get("missing_run_count")
    if missing is None:
        missing = max(total - completed, 0)
    return f"{completed} / {total} completed, {missing} missing"


def confirm_resume_choice(experiment, experiment_name: str = "") -> str:
    """Report an incomplete experiment and ask whether to resume, overwrite or stop."""
    print("=" * 60)
    print("INCOMPLETE EXPERIMENT FOUND")
    print("=" * 60)
    if experiment_name:
        print(f"  name       : {experiment_name}")
    print(f"  experiment : {experiment.get('id')}")
    print(f"  progress   : {describe_experiment(experiment)}")
    print()
    print(f"  {RESUME_OPTION} - Resume: run only the missing or failed samples")
    print(f"  {OVERWRITE_OPTION} - Overwrite: start a new experiment from scratch")
    print(f"  {STOP_OPTION} - Stop: cancel and change the split values")

    while True:
        try:
            answer = input(
                f"Choose {RESUME_OPTION}, {OVERWRITE_OPTION} or {STOP_OPTION}: "
            )
        except EOFError:
            return STOP_OPTION

        choice = answer.strip().upper()
        if choice in (RESUME_OPTION, OVERWRITE_OPTION, STOP_OPTION):
            return choice

        print(
            f"Invalid choice. Type {RESUME_OPTION}, {OVERWRITE_OPTION} "
            f"or {STOP_OPTION}."
        )


class ExperimentIdWatcher(threading.Thread):
    """Poll Phoenix for the experiment a run just created and store its ID.

    The ID is written to the progress record as soon as the experiment appears,
    so an interrupted run can still be resumed from the record.
    """

    def __init__(
        self,
        client,
        dataset_id: str,
        experiment_name: str,
        started_at,
        progress_file,
        known_experiment_ids=None,
        interval: float = 2.0,
    ):
        super().__init__(daemon=True)
        self._client = client
        self._dataset_id = dataset_id
        self._experiment_name = experiment_name
        self._started_at = started_at
        self._progress_file = progress_file
        self._known_experiment_ids = list(known_experiment_ids or [])
        self._interval = interval
        self._stop_event = threading.Event()
        self._warned = False
        self.experiment_id = None

    def run(self):
        while not self._stop_event.is_set():
            try:
                experiments = list_dataset_experiments(self._client, self._dataset_id)
                match = find_experiment(
                    experiments,
                    self._experiment_name,
                    self._started_at,
                    self._known_experiment_ids,
                )
            except Exception as error:
                if not self._warned:
                    print(f"Experiment ID watcher warning: {error}")
                    self._warned = True
                match = None

            if match:
                self.experiment_id = match.get("id")
                update_progress_experiment_id(self._progress_file, self.experiment_id)
                return

            self._stop_event.wait(self._interval)

    def stop(self):
        self._stop_event.set()
