# Evaluation / dataset configuration.

PHOENIX_BASE_URL = "http://localhost:6006"

# Dataset A
DATASET_A_NAME = "QA Playground"
DATASET_A_JSON_PATH = "evals/raw_eval_data/qa_playground.json"
DATASET_A_DESCRIPTION = "First golden dataset to evaluate the browser automation system based on the website named QA Playground from url https://qa-playground-automation-testing.onrender.com/"
DATASET_A_INPUT_KEY = "task"

# Dataset B (information retrieval)
DATASET_B_NAME = "Information Retrieval"
DATASET_B_CSV_PATH = "evals/raw_eval_data/information_retrieval.csv"
DATASET_B_DESCRIPTION = "100 paraphrased questions (30 easy / 40 medium / 30 hard) for testing a browser agent's information retrieval on the QA Playground storefront: product data, page content and docs."
DATASET_B_INPUT_KEY = "question"
DATASET_B_OUTPUT_KEY = "expected_answer"
DATASET_B_SPLIT_KEY = "splits"
