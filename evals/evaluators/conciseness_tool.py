# Code-based evaluators for the conciseness tool summary returned by the agent.
#
# Each evaluator reads the `conciseness_tool` output dict:
#     {"called": bool, "call_count": int, "is_last": bool}
# A missing or malformed summary is treated as "not called" instead of an error,
# because the agent only omits the field when the tool never ran.

from phoenix.evals import create_evaluator

CALLED_LABEL = "called"
NOT_CALLED_LABEL = "not_called"
CALLED_ONCE_LABEL = "called_once"
CALLED_MULTIPLE_LABEL = "called_multiple"
IS_LAST_LABEL = "is_last"
NOT_LAST_LABEL = "not_last"

CALLED_LABELS = [CALLED_LABEL, NOT_CALLED_LABEL]
CALL_COUNT_LABELS = [NOT_CALLED_LABEL, CALLED_ONCE_LABEL, CALLED_MULTIPLE_LABEL]
IS_LAST_LABELS = [IS_LAST_LABEL, NOT_LAST_LABEL, NOT_CALLED_LABEL]


def normalize_conciseness_tool_summary(payload):
    """Return a consistent summary, defaulting a missing payload to not called."""
    if not isinstance(payload, dict):
        payload = {}

    call_count = payload.get("call_count", 0)
    if isinstance(call_count, bool) or not isinstance(call_count, int):
        call_count = 0
    call_count = max(call_count, 0)

    called = bool(payload.get("called"))
    if call_count > 0:
        called = True
    elif called:
        call_count = 1

    return {
        "called": called,
        "call_count": call_count,
        "is_last": called and bool(payload.get("is_last")),
    }


@create_evaluator(
    name="conciseness_tool_called",
    kind="code",
    direction="neutral",
)
def conciseness_tool_called(conciseness_tool) -> dict:
    """Label whether the conciseness tool was called at all."""
    summary = normalize_conciseness_tool_summary(conciseness_tool)
    if summary["called"]:
        return {
            "score": 1.0,
            "label": CALLED_LABEL,
            "explanation": "The conciseness tool was called.",
        }
    return {
        "score": 0.0,
        "label": NOT_CALLED_LABEL,
        "explanation": "The conciseness tool was not called.",
    }


@create_evaluator(
    name="conciseness_tool_call_count",
    kind="code",
    direction="neutral",
)
def conciseness_tool_call_count(conciseness_tool) -> dict:
    """Label how often the conciseness tool was called, bucketed into three groups."""
    summary = normalize_conciseness_tool_summary(conciseness_tool)
    call_count = summary["call_count"]

    if call_count == 0:
        label = NOT_CALLED_LABEL
    elif call_count == 1:
        label = CALLED_ONCE_LABEL
    else:
        label = CALLED_MULTIPLE_LABEL

    return {
        "score": float(call_count),
        "label": label,
        "explanation": f"The conciseness tool was called {call_count} time(s).",
    }


@create_evaluator(
    name="conciseness_tool_is_last",
    kind="code",
    direction="neutral",
)
def conciseness_tool_is_last(conciseness_tool) -> dict:
    """Label whether the conciseness tool was the final tool call of the run."""
    summary = normalize_conciseness_tool_summary(conciseness_tool)

    if not summary["called"]:
        return {
            "score": 0.0,
            "label": NOT_CALLED_LABEL,
            "explanation": "The conciseness tool was not called.",
        }
    if summary["is_last"]:
        return {
            "score": 1.0,
            "label": IS_LAST_LABEL,
            "explanation": "The conciseness tool was the last tool call.",
        }
    return {
        "score": 0.0,
        "label": NOT_LAST_LABEL,
        "explanation": "The conciseness tool was called, but not as the last tool call.",
    }


conciseness_tool_called.labels = list(CALLED_LABELS)
conciseness_tool_call_count.labels = list(CALL_COUNT_LABELS)
conciseness_tool_is_last.labels = list(IS_LAST_LABELS)
