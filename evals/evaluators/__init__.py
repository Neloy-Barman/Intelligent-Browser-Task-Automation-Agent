from phoenix.evals import ClassificationEvaluator
from phoenix.evals.metrics import (
    ConcisenessEvaluator,
    ToolInvocationEvaluator,
    ToolSelectionEvaluator,
)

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
from evals.evaluators.tool_selection import (
    format_tool_selection,
    get_available_tools,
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

tool_selection_evaluator = ToolSelectionEvaluator(
    llm=decision_llm,
    **invocation_parameters,
)

tool_invocation_evaluator = ToolInvocationEvaluator(
    llm=decision_llm,
    **invocation_parameters,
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
    # Tool selection judge. `available_tools` is the generated agent tool
    # snapshot and `tool_selection` is the run's tool-call sequence rendered as
    # text.
    "tool_selection": {
        "evaluator": tool_selection_evaluator,
        "input_fields": {
            "input": ("example", "input.question"),
            "tool_selection": ("run", "tool_calls_sequence"),
        },
        "input_transforms": {
            "tool_selection": format_tool_selection,
        },
        "input_constants": {
            "available_tools": get_available_tools,
        },
        "input_defaults": {
            "tool_selection": [],
        },
    },
    # Tool invocation judge. Same inputs as the tool selection judge: the agent
    # tool snapshot and the run's tool-call sequence rendered as text.
    "tool_invocation": {
        "evaluator": tool_invocation_evaluator,
        "input_fields": {
            "input": ("example", "input.question"),
            "tool_selection": ("run", "tool_calls_sequence"),
        },
        "input_transforms": {
            "tool_selection": format_tool_selection,
        },
        "input_constants": {
            "available_tools": get_available_tools,
        },
        "input_defaults": {
            "tool_selection": [],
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
