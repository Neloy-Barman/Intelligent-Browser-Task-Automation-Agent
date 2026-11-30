# Run command: python evals/datasets/dataset_inserter.py

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from phoenix.client import Client

from config.eval_config import (
    DATASET_A_DESCRIPTION,
    DATASET_A_INPUT_KEY,
    DATASET_A_JSON_PATH,
    DATASET_A_NAME,
    DATASET_B_CSV_PATH,
    DATASET_B_DESCRIPTION,
    DATASET_B_INPUT_KEY,
    DATASET_B_NAME,
    DATASET_B_OUTPUT_KEY,
    DATASET_B_SPLIT_KEY,
    PHOENIX_BASE_URL,
)


def insert_dataset_from_csv(
    csv_path: str,
    dataset_name: str,
    input_key: str,
    output_key: str,
    split_key: str | None = None,
    dataset_description=None,
    metadata_keys=None,
):
    """Read a golden dataset CSV and insert it into Arize Phoenix."""
    import pandas as pd

    # Auto-detect remaining columns as metadata keys if not provided
    if metadata_keys is None:
        df = pd.read_csv(
            csv_path,
        )
        metadata_keys = [
            col
            for col in df.columns
            if col
            not in {
                input_key,
                output_key,
                split_key,
            }
        ]

    client = Client(base_url=PHOENIX_BASE_URL)

    kwargs = {
        "name": dataset_name,
        "csv_file_path": csv_path,
        "input_keys": [input_key],
        "output_keys": [output_key],
        "metadata_keys": metadata_keys,
    }
    if split_key is not None:
        kwargs["split_key"] = split_key
    if dataset_description is not None:
        kwargs["dataset_description"] = dataset_description

    dataset = client.datasets.create_dataset(**kwargs)
    return dataset


def insert_dataset(
    json_path: str, dataset_name: str, input_key: str, dataset_description=None
):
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


# (Runner moved to evals/datasets/runner.py)
