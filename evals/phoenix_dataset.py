# Run command: python evals/phoenix_dataset.py

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from phoenix.client import Client

from config.eval_config import (
    DATASET_A_DESCRIPTION,
    DATASET_A_INPUT_KEY,
    DATASET_A_JSON_PATH,
    DATASET_A_NAME,
    PHOENIX_BASE_URL,
)


def insert_dataset(json_path: str, dataset_name: str, input_key: str, dataset_description=None):
    """Read a golden dataset JSON and insert it into Arize Phoenix."""
    path = Path(json_path)
    with path.open() as f:
        entries = json.load(f)

    if not isinstance(entries, list):
        entries = [entries]

    examples = [
        {
            "input": {input_key: entry["task"]},
            "output": {},
            "metadata": {"website": entry["website"]},
        }
        for entry in entries
    ]

    client = Client(base_url=PHOENIX_BASE_URL)
    kwargs = {
        "name": dataset_name,
        "examples": examples,
        "input_keys": [input_key],
        "metadata_keys": ["website"],
    }
    if dataset_description is not None:
        kwargs["dataset_description"] = dataset_description

    dataset = client.datasets.create_dataset(**kwargs)
    return dataset


if __name__ == "__main__":
    # Inserting dataset A (QA Playground) into Arize Phoenix
    dataset = insert_dataset(
        DATASET_A_JSON_PATH,
        DATASET_A_NAME,
        DATASET_A_INPUT_KEY,
        DATASET_A_DESCRIPTION,
    )
    print("Inserted dataset:")
    print("  id:", getattr(dataset, "id", None))
    print("  name:", getattr(dataset, "name", None))
    print("  version_id:", getattr(dataset, "version_id", None))
    print("  description:", getattr(dataset, "description", None))
    print("  all attributes:", [a for a in dir(dataset) if not a.startswith("_")])
