from phoenix.evals import ClassificationEvaluator
from phoenix.evals.metrics import ConcisenessEvaluator

from evals.evaluators.templates.correctness import CORRECTNESS_PROMPT
from llm_providers.decision_llm_provider import decision_llm

correctness_evaluator = ClassificationEvaluator(
    name="correctness",
    llm=decision_llm,
    prompt_template=CORRECTNESS_PROMPT,
    choices={
        "incorrect": 0,
        "correct": 1,
    },
    include_explanation=True,
)

conciseness_evaluator = ConcisenessEvaluator(
    llm=decision_llm,
)

# Registry of available evaluators. Each entry maps an evaluator name to its
# evaluator instance and the input fields it expects.
# Input fields are declared as (source, column) tuples:
#   source="example" -> read from the dataset example using the dot-path column
#   source="run"     -> read from the experiment run's output dict using the key
EVALUATORS = {
    "correctness": {
        "evaluator": correctness_evaluator,
        "input_fields": {
            "query": ("example", "input.question"),
            "expected_answer": ("example", "output.expected_answer"),
            "agent_output": ("run", "agent_output"),
        },
    },
    "conciseness": {
        "evaluator": conciseness_evaluator,
        "input_fields": {
            "input": ("example", "input.question"),
            "output": ("run", "agent_output"),
        },
    },
}
