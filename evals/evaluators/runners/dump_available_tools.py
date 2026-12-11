# Run command: python evals/evaluators/runners/dump_available_tools.py
#
# Writes the tool snapshot used by the `tool_selection` judge to
# config/evals/evaluators/available_tools.txt. Run it again whenever the
# browser agent's tools change.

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

from crewai_tools import FileReadTool, MCPServerAdapter
from crewai.utilities.string_utils import sanitize_tool_name

from config.base_config import BASE_DIR
from custom_tools.prompt_user_input import prompt_user_input
from evals.evaluators.tool_selection import AVAILABLE_TOOLS_PATH
from mcp_servers.playwright_mcp import playwright_mcp_server_params

# MCP tool descriptions embed their own name, argument schema and description.
# Only the description part is kept so the snapshot stays compact.
TOOL_DESCRIPTION_MARKER = "Tool Description:"


def build_agent_tools():
    """Return the same tools the browser automation agent receives."""
    local_tools = [
        FileReadTool(
            base_dir=str(BASE_DIR),
        ),
        prompt_user_input,
    ]

    with MCPServerAdapter(playwright_mcp_server_params) as mcp_tools:
        return local_tools + list(mcp_tools)


def format_tool(tool):
    """Render one tool as a single line using the name the model actually sees."""
    name = sanitize_tool_name(getattr(tool, "name", None) or "unknown_tool")

    description = " ".join(str(getattr(tool, "description", "") or "").split())
    marker = description.find(TOOL_DESCRIPTION_MARKER)
    if marker != -1:
        description = description[marker + len(TOOL_DESCRIPTION_MARKER) :].strip()

    schema = getattr(tool, "args_schema", None)
    parameters = list(schema.model_fields) if schema is not None else []

    line = f"{name}: {description}"
    if parameters:
        line += f" Parameters: {', '.join(parameters)}."
    return line


def format_available_tools(tools):
    """Render every tool as one line."""
    return "\n".join(format_tool(tool) for tool in tools)


def main():
    tools = build_agent_tools()

    AVAILABLE_TOOLS_PATH.parent.mkdir(parents=True, exist_ok=True)
    AVAILABLE_TOOLS_PATH.write_text(
        format_available_tools(tools) + "\n",
        encoding="utf-8",
    )

    print(f"[dump_available_tools] tools: {len(tools)}")
    print(f"[dump_available_tools] written: {AVAILABLE_TOOLS_PATH}")
    for tool in tools:
        print(f"  - {sanitize_tool_name(tool.name)}")


if __name__ == "__main__":
    main()
