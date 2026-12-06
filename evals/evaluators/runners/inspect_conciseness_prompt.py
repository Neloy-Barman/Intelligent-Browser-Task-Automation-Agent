# Run command: python evals/evaluators/runners/inspect_conciseness_prompt.py

import os
import sys

sys.path.insert(
    0,
    os.path.abspath(
        os.path.join(
            os.path.dirname(__file__),
            "..",
            "..",
            "..",
        ),
    ),
)

from evals.evaluators import conciseness_evaluator


if __name__ == "__main__":
    template = conciseness_evaluator.prompt_template

    print(f"evaluator: {conciseness_evaluator.name}")
    print(f"labels: {conciseness_evaluator.label_score_map}")
    print()

    for message in template.template:
        print(f"[{message['role']}]")
        print(message["content"])
        print()
