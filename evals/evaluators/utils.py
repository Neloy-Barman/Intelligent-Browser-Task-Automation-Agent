# Shared evaluator utilities reused across evals/evaluators runners.

from evals.experiments.utils import (
    is_aggregate_runs_file,
    resolve_runs_files,
)


def is_missing_output(value):
    """Return True when an agent output should be treated as missing."""
    if value is None:
        return True
    if isinstance(value, str):
        return value.strip() in ("", "None", "none")
    return False
