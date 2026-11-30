# Run command: python evals/datasets/runner.py

import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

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
)
from evals.datasets.dataset_inserter import insert_dataset, insert_dataset_from_csv


def main():
    # # Insert dataset A (QA Playground)
    # dataset_a = insert_dataset(
    #     DATASET_A_JSON_PATH,
    #     DATASET_A_NAME,
    #     DATASET_A_INPUT_KEY,
    #     DATASET_A_DESCRIPTION,
    # )
    # print("Inserted dataset A:")
    # print("  id:", getattr(dataset_a, "id", None))
    # print("  name:", getattr(dataset_a, "name", None))
    # print("  version_id:", getattr(dataset_a, "version_id", None))
    # print("  description:", getattr(dataset_a, "description", None))

    # Insert dataset B (Information Retrieval)
    dataset_b = insert_dataset_from_csv(
        csv_path=DATASET_B_CSV_PATH,
        dataset_name=DATASET_B_NAME,
        input_key=DATASET_B_INPUT_KEY,
        output_key=DATASET_B_OUTPUT_KEY,
        split_key=DATASET_B_SPLIT_KEY,
        dataset_description=DATASET_B_DESCRIPTION,
    )
    print("Inserted dataset B:")
    print("  id:", getattr(dataset_b, "id", None))
    print("  name:", getattr(dataset_b, "name", None))
    print("  version_id:", getattr(dataset_b, "version_id", None))
    print("  description:", getattr(dataset_b, "description", None))


if __name__ == "__main__":
    main()
