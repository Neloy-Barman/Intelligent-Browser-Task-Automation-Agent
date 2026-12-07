from phoenix.evals import ClassificationEvaluator
from phoenix.evals.metrics import ConcisenessEvaluator

from config.evals.evaluators.correctness import (
    CORRECTNESS_PROMPT,
    MAX_COMPLETION_TOKENS,
    TEMPERATURE,
)
from evals.evaluators.conciseness_tool import (
    conciseness_tool_call_count,
    conciseness_tool_called,
    conciseness_tool_is_last,
)
from llm_providers.decision_llm_provider import decision_llm

invocation_parameters = {"temperature": TEMPERATURE}
if MAX_COMPLETION_TOKENS is not None:
    invocation_parameters["max_completion_tokens"] = MAX_COMPLETION_TOKENS

correctness_evaluator = ClassificationEvaluator(
    name="correctness",
    llm=decision_llm,
    prompt_template=CORRECTNESS_PROMPT,
    choices={
        "incorrect": 0,
        "correct": 1,
    },
    include_explanation=True,
    **invocation_parameters,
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
    "conciseness_tool_called": {
        "evaluator": conciseness_tool_called,
        "input_fields": {
            "conciseness_tool": ("run", "conciseness_tool"),
        },
        "input_defaults": {
            "conciseness_tool": {},
        },
        "annotator_kind": "CODE",
    },
    "conciseness_tool_call_count": {
        "evaluator": conciseness_tool_call_count,
        "input_fields": {
            "conciseness_tool": ("run", "conciseness_tool"),
        },
        "input_defaults": {
            "conciseness_tool": {},
        },
        "annotator_kind": "CODE",
    },
    "conciseness_tool_is_last": {
        "evaluator": conciseness_tool_is_last,
        "input_fields": {
            "conciseness_tool": ("run", "conciseness_tool"),
        },
        "input_defaults": {
            "conciseness_tool": {},
        },
        "annotator_kind": "CODE",
    },
}
