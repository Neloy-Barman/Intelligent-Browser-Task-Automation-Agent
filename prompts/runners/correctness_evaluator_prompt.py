# Run command: python prompts/runners/correctness_evaluator_prompt.py

import os
import sys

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

from prompts.manager import create_prompt

NAME = "correctness-evaluator"
ROLE = "user"
TEMPLATE_FORMAT = "F_STRING"
TAG = "dev"
TEMPERATURE = 0.0
DESCRIPTION = "Grades a browser-automation agent's answer as correct or incorrect."

PROMPT = """You are an evaluation judge for a browser automation agent.

User query:
{query}

Expected answer:
{expected_answer}

Agent output:
{agent_output}

Decide whether the agent output correctly answers the user query.
- Mark it "correct" when the agent output contains the expected answer or a
  clearly equivalent answer. Extra wording, explanation, or formatting is fine.
- Mark it "incorrect" when the answer is missing, wrong, contradicts the
  expected answer, or answers a different question.
"""

CORRECTNESS_PROMPT = PROMPT

if __name__ == "__main__":
    version = create_prompt(
        NAME,
        PROMPT,
        role=ROLE,
        template_format=TEMPLATE_FORMAT,
        temperature=TEMPERATURE,
        description=DESCRIPTION,
        tag=TAG,
    )

    print("Created correctness prompt version:")
    print("  id:", version.id)
    print("  tag:", TAG)
    print("  temperature:", TEMPERATURE)
