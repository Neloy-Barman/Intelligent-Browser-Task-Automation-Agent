import os
import sys
from typing import Any, Callable, Sequence

sys.path.insert(
    0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
)

from phoenix.client import Client


class ExperimentRunner:
    """Runs Phoenix experiments dynamically over a dataset."""

    def __init__(self, base_url: str = "http://localhost:6006"):
        self.client = Client(base_url=base_url)

    def run(
        self,
        dataset_name: str,
        task: Callable,
        experiment_name: str,
        evaluators: Sequence[Callable] | None = None,
        limit: int | None = None,
        splits: Sequence[str] | None = None,
        experiment_description: str | None = None,
    ):
        """Run an experiment and return its metadata.

        Args:
            dataset_name: Name of the Phoenix dataset to run against.
            task: Callable taking a DatasetExample and returning the output.
            experiment_name: Name of the experiment (required).
            evaluators: Optional list of evaluator callables.
            limit: Optional number of dataset rows to use (creates a subset
                dataset; otherwise the full dataset is used).
            splits: Optional list of split names to filter the dataset by
                (e.g. ["split1", "split2"]). Only rows in those splits are used.
            experiment_description: Optional description.

        Returns:
            The experiment object returned by Phoenix.
        """
        dataset = self.client.datasets.get_dataset(
            dataset=dataset_name,
            splits=splits,
        )

        subset_name = None
        # Optionally limit to the first N examples by creating a subset dataset
        if limit is not None and limit > 0 and limit < len(dataset.examples):
            subset_examples = dataset.examples[:limit]
            subset_name = f"{dataset_name}_subset_{limit}"
            first = subset_examples[0] if subset_examples else {}
            input_keys = list(first.get("input", {}).keys()) if first else None
            metadata_keys = list(first.get("metadata", {}).keys()) if first else None
            dataset = self.client.datasets.create_dataset(
                name=subset_name,
                examples=subset_examples,
                input_keys=input_keys,
                metadata_keys=metadata_keys,
            )

        try:
            experiment = self.client.experiments.run_experiment(
                dataset=dataset,
                task=task,
                evaluators=evaluators if evaluators else None,
                experiment_name=experiment_name,
                experiment_description=experiment_description,
                print_summary=True,
            )
        finally:
            # Clean up temporary subset dataset so it doesn't linger in Phoenix
            if subset_name is not None:
                try:
                    import httpx

                    httpx.delete(
                        f"{self.client.base_url}/v1/datasets/{dataset.id}",
                        timeout=10,
                    )
                except Exception as error:
                    print(f"Warning: failed to delete temporary dataset: {error}")

        return experiment

    def resume(
        self,
        experiment_id: str,
        task: Callable,
        evaluators: Sequence[Callable] | None = None,
        print_summary: bool = True,
        timeout: int = 60,
        retries: int = 3,
    ):
        """Resume an incomplete experiment, running only its missing/failed runs.

        Args:
            experiment_id: Phoenix experiment ID to resume.
            task: Callable taking a DatasetExample and returning the output.
            evaluators: Optional list of evaluator callables for completed runs.
            print_summary: Whether Phoenix prints its summary.
            timeout: Per-task execution timeout in seconds.
            retries: Number of retries per failed task.

        Returns:
            The refreshed experiment record (with run counts).
        """
        self.client.experiments.resume_experiment(
            experiment_id=experiment_id,
            task=task,
            evaluators=evaluators if evaluators else None,
            print_summary=print_summary,
            timeout=timeout,
            retries=retries,
        )
        return self.client.experiments.get(experiment_id=experiment_id)


if __name__ == "__main__":
    def example_task(example):
        return f"Echo: {example.input.get('task', '')}"

    runner = ExperimentRunner()
    exp = runner.run(
        dataset_name="QA Playground",
        task=example_task,
        experiment_name="qa-playground-test",
        evaluators=None,
        limit=2,
        splits=None,
    )
    print("Experiment:")
    print("  id:", getattr(exp, "experiment_id", None))
    print("  dataset_id:", getattr(exp, "dataset_id", None))


# Splits-only run method (commented out; no subset creation/deletion):
# def run_splits_only(
#     self,
#     dataset_name: str,
#     task: Callable,
#     experiment_name: str,
#     evaluators: Sequence[Callable] | None = None,
#     splits: Sequence[str] | None = None,
#     experiment_description: str | None = None,
# ):
#     dataset = self.client.datasets.get_dataset(
#         dataset=dataset_name,
#         splits=splits,
#     )
#     experiment = self.client.experiments.run_experiment(
#         dataset=dataset,
#         task=task,
#         evaluators=evaluators if evaluators else None,
#         experiment_name=experiment_name,
#         experiment_description=experiment_description,
#         print_summary=True,
#     )
#     return experiment
