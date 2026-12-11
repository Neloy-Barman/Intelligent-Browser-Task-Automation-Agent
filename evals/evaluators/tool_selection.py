# Helpers that turn the run's `tool_calls_sequence` into the strings the
# Phoenix `ToolSelectionEvaluator` expects.

import json

from config.base_config import BASE_DIR

# Snapshot of the tools passed to the browser automation agent. It is generated
# by `evals/evaluators/runners/dump_available_tools.py`.
AVAILABLE_TOOLS_PATH = (
    BASE_DIR / "config" / "evals" / "evaluators" / "available_tools.txt"
)

# Arguments are shortened so a single call cannot flood the judge prompt.
MAX_ARGUMENTS_CHARS = 400
NO_TOOL_CALLED_TEXT = "No tool was called."


def format_tool_selection(tool_calls):
    """Render a run's tool-call sequence as a numbered list of tool calls."""
    if not tool_calls:
        return NO_TOOL_CALLED_TEXT

    lines = []
    for index, call in enumerate(tool_calls, start=1):
        if not isinstance(call, dict):
            continue

        tool_name = call.get("tool_name") or "unknown_tool"
        arguments = call.get("arguments")
        if isinstance(arguments, str):
            arguments = " ".join(arguments.split())
        elif arguments:
            arguments = json.dumps(arguments, ensure_ascii=False)
        else:
            arguments = ""
        if len(arguments) > MAX_ARGUMENTS_CHARS:
            arguments = arguments[:MAX_ARGUMENTS_CHARS] + "..."

        sequence = call.get("sequence") or index
        lines.append(f"{sequence}. {tool_name}({arguments})")

    return "\n".join(lines) if lines else NO_TOOL_CALLED_TEXT


def get_available_tools():
    """Return the snapshot of the tools passed to the browser automation agent."""
    return AVAILABLE_TOOLS_PATH.read_text(encoding="utf-8").strip()
